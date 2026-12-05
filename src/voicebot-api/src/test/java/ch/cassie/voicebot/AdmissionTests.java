package ch.cassie.voicebot;

import static org.assertj.core.api.Assertions.assertThat;

import java.net.InetSocketAddress;
import java.util.concurrent.TimeUnit;
import java.util.function.BooleanSupplier;

import ch.cassie.pipeline.FakePipeline;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ConfigurableApplicationContext;
import org.springframework.http.HttpHeaders;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

/** Who may start a call: at most two open, one per client (behind a trusted gateway), five messages a minute. */
@SpringBootTest(classes = VoicebotApiApplication.class, webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = {"server.address=127.0.0.1", "voicebot.max-calls=2", "voicebot.max-calls-per-client=1",
                "voicebot.trusted-proxy=true", "voicebot.max-messages-per-minute=5"})
class AdmissionTests {

    private static ConfigurableApplicationContext pipeline;

    @Value("${local.server.port}")
    int port;

    @Autowired
    VoiceRelay relay;

    @DynamicPropertySource
    static void settings(DynamicPropertyRegistry registry) {
        pipeline = FakePipeline.start();
        registry.add("voicebot.pipeline-url",
                () -> "http://127.0.0.1:" + pipeline.getEnvironment().getProperty("local.server.port"));
    }

    @AfterAll
    static void stop() {
        pipeline.close();
    }

    @BeforeEach
    void noCallOpen() throws Exception {
        waitFor(() -> relay.openCalls() == 0);
    }

    private TestBrowser from(String client) throws Exception {
        return TestBrowser.open("ws://127.0.0.1:" + port + "/ws", "X-Forwarded-For", client + ", 10.9.9.9");
    }

    private static void waitFor(BooleanSupplier condition) throws Exception {
        long until = System.nanoTime() + TimeUnit.SECONDS.toNanos(10);
        while (!condition.getAsBoolean()) {
            if (System.nanoTime() > until) {
                throw new AssertionError("not within 10 s");
            }
            Thread.sleep(20);
        }
    }

    @Test
    void aCallOverTheLimitIsTurnedAwayBeforeThePipelineHearsOfIt() throws Exception {
        TestBrowser a = from("10.0.0.1");
        a.next();
        TestBrowser b = from("10.0.0.2");
        b.next();
        int calls = FakePipeline.handshakes.size();
        TestBrowser c = from("10.0.0.3");
        assertThat(c.closed.get(10, TimeUnit.SECONDS)).isEqualTo(1013);
        assertThat(c.closeReason).isEqualTo("busy");
        assertThat(FakePipeline.handshakes).hasSize(calls);
        assertThat(relay.openCalls()).isEqualTo(2);

        // a call that ends frees its place
        a.close();
        waitFor(() -> relay.openCalls() == 1);
        TestBrowser d = from("10.0.0.3");
        assertThat(d.next()).isEqualTo("{\"type\":\"ready\"}");
        b.close();
        d.close();
        waitFor(() -> relay.openCalls() == 0);
    }

    @Test
    void oneCallPerClient() throws Exception {
        TestBrowser a = from("10.0.0.1");
        a.next();
        TestBrowser again = from("10.0.0.1");
        assertThat(again.closed.get(10, TimeUnit.SECONDS)).isEqualTo(1013);
        assertThat(again.closeReason).isEqualTo("busy");
        TestBrowser b = from("10.0.0.2");
        assertThat(b.next()).isEqualTo("{\"type\":\"ready\"}");
        a.close();
        b.close();
        waitFor(() -> relay.openCalls() == 0);
    }

    @Test
    void aPlaceIsGivenBackOnceWhenBothEndsHangUp() throws Exception {
        TestBrowser a = from("10.0.0.1");
        a.next();
        a.send("bye");  // the pipeline hangs up, then the browser's side closes too: two events, one call
        assertThat(a.closed.get(10, TimeUnit.SECONDS)).isEqualTo(4001);
        waitFor(() -> relay.openCalls() == 0);
        Thread.sleep(300);
        assertThat(relay.openCalls()).isZero();
        // the client may call again, and only once
        TestBrowser b = from("10.0.0.1");
        b.next();
        TestBrowser c = from("10.0.0.1");
        assertThat(c.closed.get(10, TimeUnit.SECONDS)).isEqualTo(1013);
        b.close();
        waitFor(() -> relay.openCalls() == 0);
    }

    @Test
    void tooManyMessagesInAMinuteEndTheCall() throws Exception {
        TestBrowser a = from("10.0.0.1");
        a.next();
        for (int i = 0; i < 5; i++) {
            a.send("{\"type\":\"client_log\",\"message\":\"" + i + "\"}");
            assertThat(a.next()).contains("\"" + i + "\"");
        }
        a.send("{\"type\":\"client_log\",\"message\":\"one too many\"}");
        assertThat(a.closed.get(10, TimeUnit.SECONDS)).isEqualTo(1008);
        waitFor(() -> relay.openCalls() == 0);
    }

    @Test
    void ticketsCountOnce() {
        Admission admission = new Admission(1, 0);
        Admission.Ticket ticket = admission.admit("a");
        assertThat(ticket).isNotNull();
        assertThat(admission.admit("b")).isNull();
        ticket.release();
        ticket.release();
        assertThat(admission.open()).isZero();
        assertThat(admission.open("a")).isZero();
        assertThat(admission.admit("b")).isNotNull();
        assertThat(admission.open()).isEqualTo(1);
    }

    @Test
    void theClientIsTheConnectionUnlessAGatewayIsTrusted() {
        InetSocketAddress remote = new InetSocketAddress("127.0.0.1", 50000);
        HttpHeaders headers = new HttpHeaders();
        headers.add("X-Forwarded-For", " 203.0.113.7 , 10.0.0.1");
        assertThat(VoiceRelay.client(remote, headers, false)).isEqualTo("127.0.0.1");
        assertThat(VoiceRelay.client(remote, headers, true)).isEqualTo("203.0.113.7");
        assertThat(VoiceRelay.client(remote, new HttpHeaders(), true)).isEqualTo("127.0.0.1");
        assertThat(VoiceRelay.client(null, null, true)).isEqualTo("unknown");
    }
}
