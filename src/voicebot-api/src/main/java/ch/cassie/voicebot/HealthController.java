package ch.cassie.voicebot;

import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;
import tools.jackson.databind.node.ObjectNode;

/**
 * {@code GET /api/health}: what the page asks before it talks for real, and what a gateway in front can poll.
 *
 * <p>The answer is the pipeline's own health (models, speech-to-text, engine) with {@code "backend": "java"}
 * added, so the page sees what it saw when it asked the pipeline directly. Without a pipeline it is 503.
 */
@RestController
class HealthController {

    private static final Logger log = LoggerFactory.getLogger(HealthController.class);
    /** The page gives up after 1.2 s (LIVE_PROBE_MS in voicebot.ts): answer before that, also when the pipeline hangs. */
    private static final Duration PATIENCE = Duration.ofMillis(1000);

    private final VoicebotProperties settings;
    private final JsonMapper json;
    private final HttpClient http = HttpClient.newBuilder().connectTimeout(PATIENCE).build();

    HealthController(VoicebotProperties settings, JsonMapper json) {
        this.settings = settings;
        this.json = json;
    }

    @GetMapping("/api/health")
    ResponseEntity<String> health() {
        try {
            HttpRequest ask = HttpRequest.newBuilder(settings.pipeline("http", "/api/health", null))
                    .timeout(PATIENCE).GET().build();
            HttpResponse<String> answer = http.send(ask, HttpResponse.BodyHandlers.ofString());
            JsonNode body = json.readTree(answer.body());
            if (body instanceof ObjectNode health) {
                health.put("backend", "java");
                return reply(answer.statusCode(), health);
            }
            log.warn("pipeline health is not a JSON object (HTTP {})", answer.statusCode());
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } catch (Exception e) {
            log.warn("pipeline health failed: {}", e.toString());
        }
        ObjectNode down = json.createObjectNode();
        down.put("status", "down");
        down.put("backend", "java");
        down.put("detail", "voice pipeline unreachable");
        return reply(503, down);
    }

    private ResponseEntity<String> reply(int status, ObjectNode body) {
        return ResponseEntity.status(status).contentType(MediaType.APPLICATION_JSON).body(json.writeValueAsString(body));
    }
}
