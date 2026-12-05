package ch.cassie.voicebot;

import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.List;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RestController;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.json.JsonMapper;
import tools.jackson.databind.node.ObjectNode;

/**
 * {@code GET /api/health}: what the page asks before it talks for real, and what a gateway in front can poll.
 *
 * <p>The answer is the pipeline's own health (models, speech-to-text, engine) with {@code "backend": "java"}
 * added, so the page sees what it saw when it asked the pipeline directly. Without a pipeline it is 503.
 * A page of another (allowed) site gets the short form: status, engine, backend.
 *
 * <p>For the platform (Azure, the gateway): {@code GET /api/live} says this process runs and asks nobody;
 * {@code GET /api/ready} is the pipeline's own {@code /api/ready}, 503 while it is not ready or not there.
 */
@RestController
class HealthController {

    private static final Logger log = LoggerFactory.getLogger(HealthController.class);
    /** The page gives up after 1.2 s (LIVE_PROBE_MS in voicebot.ts): answer before that, also when the pipeline hangs. */
    private static final Duration PATIENCE = Duration.ofMillis(1000);
    /** The platform's readiness probe has time (Azure waits seconds): give a busy pipeline a little longer. */
    static final Duration READY_PATIENCE = Duration.ofMillis(1500);

    private final VoicebotProperties settings;
    private final JsonMapper json;
    /** What a page of another site is told: whether it can talk, not which models, addresses and folders are here. */
    private static final List<String> FOR_OTHER_SITES = List.of("status", "engine", "backend", "detail");

    // HTTP/1.1: the default would offer an upgrade to HTTP/2 that the pipeline warns about on every request.
    private final HttpClient http = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1)
            .connectTimeout(PATIENCE).build();

    HealthController(VoicebotProperties settings, JsonMapper json) {
        this.settings = settings;
        this.json = json;
    }

    /** This process answers. It asks the pipeline nothing, so a slow pipeline never gets the backend restarted. */
    @GetMapping("/api/live")
    ResponseEntity<String> live() {
        ObjectNode live = json.createObjectNode();
        live.put("status", "live");
        live.put("backend", "java");
        return reply(200, live);
    }

    /** Whether a call can be taken now: 200 only when the pipeline says it is ready, within 1.5 seconds. */
    @GetMapping("/api/ready")
    ResponseEntity<String> ready(@RequestHeader(value = "Origin", required = false) String origin) {
        String detail = "voice pipeline unreachable";
        try {
            HttpRequest ask = HttpRequest.newBuilder(settings.pipeline("http", "/api/ready"))
                    .timeout(READY_PATIENCE).GET().build();
            HttpResponse<String> answer = http.send(ask, HttpResponse.BodyHandlers.ofString());
            JsonNode body = json.readTree(answer.body());
            if (body instanceof ObjectNode readiness) {
                boolean ready = answer.statusCode() == 200 && "ready".equals(readiness.path("status").asString(""));
                readiness.put("backend", "java");
                if (!ready) {
                    readiness.put("status", "not_ready");
                }
                return reply(ready ? 200 : 503, origin == null ? readiness : brief(readiness));
            }
            log.warn("pipeline readiness is not a JSON object (HTTP {})", answer.statusCode());
            detail = "voice pipeline answered HTTP " + answer.statusCode();
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } catch (Exception e) {
            log.warn("pipeline readiness failed: {}", e.toString());
        }
        ObjectNode down = json.createObjectNode();
        down.put("status", "not_ready");
        down.put("backend", "java");
        down.put("detail", detail);
        return reply(503, down);
    }

    @GetMapping("/api/health")
    ResponseEntity<String> health(@RequestHeader(value = "Origin", required = false) String origin) {
        try {
            HttpRequest ask = HttpRequest.newBuilder(settings.pipeline("http", "/api/health"))
                    .timeout(PATIENCE).GET().build();
            HttpResponse<String> answer = http.send(ask, HttpResponse.BodyHandlers.ofString());
            JsonNode body = json.readTree(answer.body());
            if (body instanceof ObjectNode health) {
                health.put("backend", "java");
                // A browser names the origin only when the page is of another site (an allowed one: the others
                // were turned away before this). The backend's own pages and tools get the full answer.
                return reply(answer.statusCode(), origin == null ? health : brief(health));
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

    private ObjectNode brief(ObjectNode health) {
        ObjectNode brief = json.createObjectNode();
        for (String name : FOR_OTHER_SITES) {
            JsonNode value = health.get(name);
            if (value != null) {
                brief.set(name, value);
            }
        }
        return brief;
    }

    private ResponseEntity<String> reply(int status, ObjectNode body) {
        return ResponseEntity.status(status).contentType(MediaType.APPLICATION_JSON).body(json.writeValueAsString(body));
    }
}
