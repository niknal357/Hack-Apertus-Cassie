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
 */
@ConfigurationProperties("voicebot")
public record VoicebotProperties(
        @DefaultValue("http://127.0.0.1:18787") URI pipelineUrl,
        @DefaultValue("../mycss-mock/dist/site") String siteDir,
        @DefaultValue("*") List<String> allowedOrigins,
        @DefaultValue("16777216") long maxMessageBytes,
        @DefaultValue("20s") Duration pingInterval,
        @DefaultValue("5s") Duration connectTimeout) {

    /** The address of a path of the pipeline, e.g. {@code pipeline("ws", "/ws")}. */
    URI pipeline(String scheme, String path, String query) {
        String base = pipelineUrl.getRawPath() == null ? "" : pipelineUrl.getRawPath().replaceAll("/+$", "");
        boolean tls = "https".equalsIgnoreCase(pipelineUrl.getScheme());
        return URI.create((tls ? scheme + "s" : scheme) + "://" + pipelineUrl.getRawAuthority() + base + path
                + (query == null || query.isEmpty() ? "" : "?" + query));
    }
}
