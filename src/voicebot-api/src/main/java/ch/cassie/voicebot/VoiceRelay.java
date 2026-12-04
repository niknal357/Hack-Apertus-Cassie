package ch.cassie.voicebot;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.locks.ReentrantLock;

import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import jakarta.websocket.Session;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpHeaders;
import org.springframework.stereotype.Component;
import org.springframework.web.socket.BinaryMessage;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.adapter.NativeWebSocketSession;
import org.springframework.web.socket.PingMessage;
import org.springframework.web.socket.PongMessage;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketHttpHeaders;
import org.springframework.web.socket.WebSocketMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.client.standard.StandardWebSocketClient;
import org.springframework.web.socket.handler.AbstractWebSocketHandler;
import org.springframework.web.socket.handler.WebSocketSessionDecorator;

/**
 * The conversation's WebSocket, {@code /ws}: one connection of a browser, one connection to the pipeline, and
 * every message of the protocol (demo-one/docs/protocol.md) passed on between them unchanged and in order.
 *
 * <p>What this backend adds is what belongs in front of a pipeline: which pages may connect, how large a
 * message may be, a ping that keeps a silent call open and ends a dead one, and one log line per conversation
 * with counts and no content. It also decides whether a call may start at all: how many may be open at once, in
 * all and from one client address. It reads no message. Of the browser's request nothing goes on to the pipeline:
 * no header (cookie, token, address) and no query. What it adds on its own connection to the pipeline are two
 * headers: the call's id ({@value #CALL_ID}) and, when the gateway in front names the logged-in customer, that
 * name ({@value #PROFILE_TOKEN}).
 */
@Component
class VoiceRelay extends AbstractWebSocketHandler {

    private static final Logger log = LoggerFactory.getLogger(VoiceRelay.class);
    private static final Long SEND_PATIENCE_MS = 120_000L;
    private static final String CALL = VoiceRelay.class.getName() + ".call";
    private static final CloseStatus NO_PIPELINE = new CloseStatus(1013, "voice pipeline unavailable");
    private static final CloseStatus BUSY = new CloseStatus(1013, "busy");
    private static final CloseStatus TOO_MANY_MESSAGES = new CloseStatus(1008, "too many messages");
    /** Headers of the connection to the pipeline, set by this backend only. */
    static final String CALL_ID = "X-Voicebot-Call-Id";
    static final String PROFILE_TOKEN = "X-Voicebot-Profile-Token";

    private final VoicebotProperties settings;
    private final StandardWebSocketClient pipelineSockets;
    private final Set<Call> calls = ConcurrentHashMap.newKeySet();
    private final Admission admission;
    private final AtomicLong counter = new AtomicLong();
    private final ScheduledExecutorService clock = Executors.newSingleThreadScheduledExecutor(r -> {
        Thread t = new Thread(r, "voice-ping");
        t.setDaemon(true);
        return t;
    });
    /** Each call is pinged on a thread of its own, so one browser that takes its time holds up no other call. */
    private final ExecutorService pingers = Executors.newVirtualThreadPerTaskExecutor();

    VoiceRelay(VoicebotProperties settings, StandardWebSocketClient pipelineSockets) {
        this.settings = settings;
        this.pipelineSockets = pipelineSockets;
        this.admission = new Admission(settings.maxCalls(), settings.maxCallsPerClient());
    }

    /** The calls open now (tests). */
    int openCalls() {
        return admission.open();
    }

    @PostConstruct
    void startPings() {
        long every = settings.pingInterval().toMillis();
        if (every > 0) {
            clock.scheduleWithFixedDelay(() -> {
                try {
                    calls.forEach(call -> {
                        if (call.pinging.compareAndSet(false, true)) {
                            pingers.execute(() -> {
                                try {
                                    call.ping(every);
                                } catch (RuntimeException e) {
                                    log.warn("call {}: ping failed: {}", call.id, e.toString());
                                } finally {
                                    call.pinging.set(false);
                                }
                            });
                        }
                    });
                } catch (RuntimeException e) {  // an exception would end the schedule for every call
                    log.warn("ping round failed: {}", e.toString());
                }
            }, every, every, TimeUnit.MILLISECONDS);
        }
    }

    @PreDestroy
    void stop() {
        clock.shutdownNow();
        pingers.shutdownNow();
        calls.forEach(call -> call.end(CloseStatus.GOING_AWAY, "backend"));
    }

    /** Pieces of a message are passed on as they arrive, see {@link VoiceSocketConfig#PIECE_BYTES}. */
    @Override
    public boolean supportsPartialMessages() {
        return true;
    }

    @Override
    public void afterConnectionEstablished(WebSocketSession browser) {
        long id = counter.incrementAndGet();
        Admission.Ticket ticket = admission.admit(
                client(browser.getRemoteAddress(), browser.getHandshakeHeaders(), settings.trustedProxy()));
        if (ticket == null) {
            // Before the pipeline hears of it: a full backend costs the pipeline nothing.
            log.warn("call {} turned away: busy ({} calls open)", id, admission.open());
            try {
                browser.close(BUSY);
            } catch (IOException | RuntimeException e) {
                // already gone
            }
            return;
        }
        Call call = new Call(id, UUID.randomUUID().toString(), browser, ticket);
        browser.getAttributes().put(CALL, call);
        patient(browser);
        calls.add(call);
        URI address = settings.pipeline("ws", "/ws");
        try {
            // Nothing of the browser's request goes along: no cookie, no token, no address, no query. Only what
            // this backend sets itself.
            WebSocketSession pipeline = pipelineSockets.execute(new PipelineSide(call),
                            upstreamHeaders(call.callId, browser.getHandshakeHeaders()), address)
                    .get(settings.connectTimeout().toMillis(), TimeUnit.MILLISECONDS);
            call.connected(pipeline);
            log.info("call {} opened ({} {})", call.id, CALL_ID, call.callId);
        } catch (Exception e) {
            if (e instanceof InterruptedException) {
                Thread.currentThread().interrupt();
            }
            log.warn("call {} ({}): the pipeline at {} did not accept it: {}", call.id, call.callId, address, e.toString());
            call.end(NO_PIPELINE, "backend");
        }
    }

    /**
     * The headers of the connection to the pipeline: the call's id always, and the customer's profile token
     * whenever {@code voicebot.identity-header} is set. A caller the gateway did not name gets an empty token:
     * the pipeline then treats the call as anonymous and ignores a profile the browser names itself.
     */
    WebSocketHttpHeaders upstreamHeaders(String callId, HttpHeaders fromBrowser) {
        WebSocketHttpHeaders headers = new WebSocketHttpHeaders();
        headers.set(CALL_ID, callId);
        String name = settings.identityHeader();
        if (!name.isEmpty()) {
            String token = fromBrowser == null ? null : fromBrowser.getFirst(name);
            headers.set(PROFILE_TOKEN, token == null ? "" : token.trim());
        }
        return headers;
    }

    /**
     * Whom a call counts for: the address of the connection, or behind a trusted gateway the first address of
     * {@code X-Forwarded-For} (the gateway must set that header, not add to one the client sent).
     */
    static String client(InetSocketAddress remote, HttpHeaders headers, boolean trustedProxy) {
        if (trustedProxy && headers != null) {
            String forwarded = headers.getFirst("X-Forwarded-For");
            if (forwarded != null) {
                String first = forwarded.split(",", 2)[0].trim();
                if (!first.isEmpty()) {
                    return first;
                }
            }
        }
        if (remote == null) {
            return "unknown";
        }
        return remote.getAddress() != null ? remote.getAddress().getHostAddress() : remote.getHostString();
    }

    /**
     * Tomcat gives a send 20 s and then drops the connection. A sentence of audio to a phone on a thin line can
     * take longer, and the pipeline alone never hung up on a slow listener.
     */
    private static void patient(WebSocketSession session) {
        if (WebSocketSessionDecorator.unwrap(session) instanceof NativeWebSocketSession with) {
            Session socket = with.getNativeSession(Session.class);
            if (socket != null) {
                socket.getUserProperties().put("org.apache.tomcat.websocket.BLOCKING_SEND_TIMEOUT", SEND_PATIENCE_MS);
            }
        }
    }

    @Override
    protected void handleTextMessage(WebSocketSession browser, TextMessage message) {
        Call call = call(browser);
        if (call != null) {
            call.fromBrowser(message);
        }
    }

    @Override
    protected void handleBinaryMessage(WebSocketSession browser, BinaryMessage message) {
        Call call = call(browser);
        if (call != null) {  // the protocol is JSON text
            call.end(CloseStatus.NOT_ACCEPTABLE, "backend");
        }
    }

    @Override
    protected void handlePongMessage(WebSocketSession browser, PongMessage message) {
        Call call = call(browser);
        if (call != null) {
            call.awaitingPong = false;
        }
    }

    @Override
    public void handleTransportError(WebSocketSession browser, Throwable error) {
        Call call = call(browser);
        if (call != null) {
            call.end(CloseStatus.SERVER_ERROR, "browser's connection failing");  // closes both ends
        }
    }

    @Override
    public void afterConnectionClosed(WebSocketSession browser, CloseStatus status) {
        Call call = call(browser);
        if (call != null) {
            call.end(status, "browser");
        }
    }

    private static Call call(WebSocketSession browser) {
        return (Call) browser.getAttributes().get(CALL);
    }

    /** The pipeline's end of one call. */
    private static final class PipelineSide extends AbstractWebSocketHandler {

        private final Call call;

        PipelineSide(Call call) {
            this.call = call;
        }

        @Override
        public boolean supportsPartialMessages() {
            return true;
        }

        @Override
        public void afterConnectionEstablished(WebSocketSession pipeline) {
            call.connected(pipeline);
        }

        @Override
        protected void handleTextMessage(WebSocketSession pipeline, TextMessage message) {
            call.fromPipeline(message);
        }

        @Override
        public void handleTransportError(WebSocketSession pipeline, Throwable error) {
            call.end(CloseStatus.SERVER_ERROR, "pipeline's connection failing");  // closes both ends
        }

        @Override
        public void afterConnectionClosed(WebSocketSession pipeline, CloseStatus status) {
            call.end(status, "pipeline");
        }
    }

    /** One conversation: the two connections and what went through them. */
    private final class Call {

        final long id;
        /** Names the call to the pipeline and in both logs. */
        final String callId;
        final WebSocketSession browser;
        final Admission.Ticket ticket;
        final long opened = System.nanoTime();
        final AtomicBoolean ended = new AtomicBoolean();
        /** A connection takes one writer at a time: a message piece, a ping or the close. */
        final ReentrantLock toBrowser = new ReentrantLock();
        final ReentrantLock toPipeline = new ReentrantLock();
        final AtomicBoolean pinging = new AtomicBoolean();
        volatile WebSocketSession pipeline;
        volatile boolean awaitingPong;  // a ping was sent and not answered yet
        volatile long pingSent;         // when
        long messageBytes;  // of the browser's message that is arriving, piece by piece
        long minuteStarted = System.nanoTime();  // the browser's messages are counted per minute
        int messagesThisMinute;
        // each written by the one thread that reads its connection, read by whoever ends the call
        volatile long messagesIn;
        volatile long bytesIn;
        volatile long messagesOut;
        volatile long bytesOut;

        Call(long id, String callId, WebSocketSession browser, Admission.Ticket ticket) {
            this.id = id;
            this.callId = callId;
            this.browser = browser;
            this.ticket = ticket;
        }

        void connected(WebSocketSession session) {
            patient(session);
            pipeline = session;
            if (ended.get()) {  // the browser left while the pipeline was answering
                close(session, toPipeline, CloseStatus.GOING_AWAY);
            }
        }

        void fromBrowser(TextMessage piece) {
            int bytes = utf8Length(piece.getPayload());
            messageBytes += bytes;
            bytesIn += bytes;
            if (messageBytes > settings.maxMessageBytes()) {
                log.warn("call {}: a message of more than {} bytes", id, settings.maxMessageBytes());
                end(CloseStatus.TOO_BIG_TO_PROCESS, "backend");
                return;
            }
            if (piece.isLast()) {
                messageBytes = 0;
                messagesIn++;
                if (tooMany()) {
                    log.warn("call {}: more than {} messages in a minute", id, settings.maxMessagesPerMinute());
                    end(TOO_MANY_MESSAGES, "backend");
                    return;
                }
            }
            WebSocketSession to = pipeline;
            if (to == null || !send(to, toPipeline, piece)) {
                end(CloseStatus.SERVER_ERROR, "pipeline");
            }
        }

        /** Whether this message is one more than a minute allows. */
        private boolean tooMany() {
            int limit = settings.maxMessagesPerMinute();
            if (limit <= 0) {
                return false;
            }
            long now = System.nanoTime();
            if (now - minuteStarted >= TimeUnit.MINUTES.toNanos(1)) {
                minuteStarted = now;
                messagesThisMinute = 0;
            }
            return ++messagesThisMinute > limit;
        }

        void fromPipeline(TextMessage piece) {
            bytesOut += utf8Length(piece.getPayload());
            if (piece.isLast()) {
                messagesOut++;
            }
            if (!send(browser, toBrowser, piece)) {
                end(CloseStatus.SERVER_ERROR, "browser");
            }
        }

        /**
         * One ping at a time, sent while nothing else is being written (an answer on its way is sign of life
         * enough). Only a ping that was sent and stays unanswered for two intervals ends the call.
         */
        void ping(long every) {
            if (ended.get()) {
                return;
            }
            if (awaitingPong) {
                if (System.nanoTime() - pingSent > TimeUnit.MILLISECONDS.toNanos(2 * every)) {
                    log.info("call {}: the browser no longer answers pings", id);
                    end(CloseStatus.SESSION_NOT_RELIABLE, "backend");
                }
                return;
            }
            if (toBrowser.tryLock()) {
                try {
                    pingSent = System.nanoTime();
                    awaitingPong = true;
                    browser.sendMessage(new PingMessage());
                } catch (IOException | RuntimeException e) {
                    awaitingPong = false;  // a connection that is gone ends through its own close or error event
                } finally {
                    toBrowser.unlock();
                }
            }
        }

        /** Ends the call once, whoever noticed first, and writes the one log line about it. */
        void end(CloseStatus status, String by) {
            if (!ended.compareAndSet(false, true)) {
                return;
            }
            calls.remove(this);
            ticket.release();
            CloseStatus sendable = sendable(status);
            // Both ends, also the one that ended it: closing a closed connection does nothing, and one that only
            // failed (a message could not be passed on, an error on the line) would otherwise stay open.
            close(browser, toBrowser, sendable);
            WebSocketSession other = pipeline;
            if (other != null) {
                close(other, toPipeline, "browser".equals(by) ? sendable : CloseStatus.GOING_AWAY);
            }
            log.info("call {} ({}) ended by the {} (code {}) after {} s: {} messages / {} bytes in, {} messages / {} bytes out",
                    id, callId, by, status.getCode(), TimeUnit.NANOSECONDS.toSeconds(System.nanoTime() - opened),
                    messagesIn, bytesIn, messagesOut, bytesOut);
        }

        private boolean send(WebSocketSession to, ReentrantLock lock, WebSocketMessage<?> message) {
            lock.lock();
            try {
                to.sendMessage(message);
                return true;
            } catch (IOException | RuntimeException e) {
                if (!ended.get()) {
                    log.warn("call {}: a message could not be passed on: {}", id, e.toString());
                }
                return false;
            } finally {
                lock.unlock();
            }
        }

        private void close(WebSocketSession session, ReentrantLock lock, CloseStatus status) {
            boolean mine = false;
            try {
                // A writer that hangs on a dead connection must not hold the close up.
                mine = lock.tryLock(2, TimeUnit.SECONDS);
                session.close(status);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            } catch (IOException | RuntimeException e) {
                // already gone
            } finally {
                if (mine) {
                    lock.unlock();
                }
            }
        }
    }

    /** A status that may be written into a close frame: 1005, 1006 and 1015 only describe a close that had none. */
    static CloseStatus sendable(CloseStatus status) {
        int code = status.getCode();
        if (code == 1005) {
            return CloseStatus.NORMAL;
        }
        if (code < 1000 || code == 1004 || code == 1006 || code == 1015 || code > 4999) {
            return CloseStatus.SERVER_ERROR;
        }
        String reason = status.getReason();
        // A close frame's reason is at most 123 bytes.
        return reason != null && utf8Length(reason) > 123 ? new CloseStatus(code) : status;
    }

    /** The number of bytes of a text in UTF-8, without making them. */
    static int utf8Length(CharSequence text) {
        int bytes = 0;
        for (int i = 0; i < text.length(); i++) {
            char c = text.charAt(i);
            if (c < 0x80) {
                bytes += 1;
            } else if (c < 0x800) {
                bytes += 2;
            } else if (Character.isHighSurrogate(c) && i + 1 < text.length() && Character.isLowSurrogate(text.charAt(i + 1))) {
                bytes += 4;
                i++;
            } else {
                bytes += 3;
            }
        }
        return bytes;
    }
}
