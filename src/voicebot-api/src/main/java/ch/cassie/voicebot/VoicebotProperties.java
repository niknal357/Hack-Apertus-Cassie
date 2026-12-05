package ch.cassie.voicebot;

import java.net.URI;
import java.time.Duration;
import java.util.List;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.boot.context.properties.bind.DefaultValue;

/**
 * Settings of the backend, each also an environment variable ({@code VOICEBOT_PIPELINE_URL}, ...).
 *
 * @param pipelineUrl      the Python pipeline, reachable from this backend only
 * @param siteDir          the built Angular site ({@code src/mycss-mock/dist/site})
 * @param allowedOrigins   origins a page may open the WebSocket from; {@code *} (any) for the prototype, the
 *                         myCSS addresses in production
 * @param maxMessageBytes  the largest WebSocket message taken from a browser
 * @param pingInterval     how often an open conversation is pinged, which keeps tunnels and proxies from
 *                         dropping a silent call; a browser that misses two pings is hung up on
 * @param connectTimeout   how long the pipeline may take to accept a conversation
 * @param production       true where real customers call: then {@code *} in the allowed origins stops the start
 * @param maxCalls         calls open at once on this instance; above it a new call is closed with 1013, 0 = no limit
 * @param maxCallsPerClient calls open at once from one client address, 0 = no limit
 * @param trustedProxy     the client address is the first entry of {@code X-Forwarded-For}, set by the gateway in
 *                         front; otherwise it is the address of the connection
 * @param identityHeader   the request header in which the gateway (Airlock) names the logged-in customer; its value
 *                         goes to the pipeline as {@code X-Voicebot-Profile-Token}. Empty: no identity is passed on
 * @param maxMessagesPerMinute messages a browser may send in one minute of a call; above it the call is closed with
 *                         1008, 0 = no limit
 */
@ConfigurationProperties("voicebot")
public record VoicebotProperties(
        @DefaultValue("http://127.0.0.1:18787") URI pipelineUrl,
        @DefaultValue("../mycss-mock/dist/site") String siteDir,
        @DefaultValue("*") List<String> allowedOrigins,
        @DefaultValue("16777216") long maxMessageBytes,
        @DefaultValue("20s") Duration pingInterval,
        @DefaultValue("5s") Duration connectTimeout,
        @DefaultValue("false") boolean production,
        @DefaultValue("0") int maxCalls,
        @DefaultValue("0") int maxCallsPerClient,
        @DefaultValue("false") boolean trustedProxy,
        @DefaultValue("") String identityHeader,
        @DefaultValue("0") int maxMessagesPerMinute) {

    public VoicebotProperties {
        allowedOrigins = allowedOrigins == null ? List.of() : allowedOrigins.stream().map(String::trim).toList();
        identityHeader = identityHeader == null ? "" : identityHeader.trim();
        if (production && allowedOrigins.contains("*")) {
            throw new IllegalArgumentException("voicebot.production=true does not allow voicebot.allowed-origins=*: "
                    + "name the pages that may connect, e.g. https://my.css.ch,capacitor://localhost");
        }
        if (maxCalls < 0 || maxCallsPerClient < 0 || maxMessagesPerMinute < 0) {
            throw new IllegalArgumentException(
                    "voicebot.max-calls, max-calls-per-client and max-messages-per-minute are 0 (no limit) or more");
        }
    }

    /** The address of a path of the pipeline, e.g. {@code pipeline("ws", "/ws")}. */
    URI pipeline(String scheme, String path) {
        String base = pipelineUrl.getRawPath() == null ? "" : pipelineUrl.getRawPath().replaceAll("/+$", "");
        boolean tls = "https".equalsIgnoreCase(pipelineUrl.getScheme()) || "wss".equalsIgnoreCase(pipelineUrl.getScheme());
        return URI.create((tls ? scheme + "s" : scheme) + "://" + pipelineUrl.getRawAuthority() + base + path);
    }
}
