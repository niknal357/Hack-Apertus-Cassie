package ch.cassie.voicebot;

import static org.assertj.core.api.Assertions.assertThat;

import java.net.ServerSocket;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.net.http.WebSocketHandshakeException;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeUnit;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

/** The backend while the pipeline is not running: it says so, and the page stays the recorded prototype. */
@SpringBootTest(classes = VoicebotApiApplication.class, webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = {"server.address=127.0.0.1", "voicebot.allowed-origins=https://my.css.example"})
class NoPipelineTests {

    @Value("${local.server.port}")
    int port;

    @DynamicPropertySource
    static void settings(DynamicPropertyRegistry registry) throws Exception {
        int free;
        try (ServerSocket socket = new ServerSocket(0)) {
            free = socket.getLocalPort();
        }
        registry.add("voicebot.pipeline-url", () -> "http://127.0.0.1:" + free);
    }

    @Test
    void healthSaysDown() throws Exception {
        HttpResponse<String> health = HttpClient.newHttpClient().send(
                HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + "/api/health")).build(),
                HttpResponse.BodyHandlers.ofString());
        assertThat(health.statusCode()).isEqualTo(503);
        assertThat(health.body()).contains("\"status\":\"down\"", "\"backend\":\"java\"");
    }

    @Test
    void onlyTheNamedOriginsMayReadTheHealthFromAnotherSite() throws Exception {
        HttpClient http = HttpClient.newHttpClient();
        URI health = URI.create("http://127.0.0.1:" + port + "/api/health");
        HttpResponse<String> app = http.send(HttpRequest.newBuilder(health).header("Origin", "https://my.css.example").build(),
                HttpResponse.BodyHandlers.ofString());
        assertThat(app.headers().firstValue("Access-Control-Allow-Origin")).hasValue("https://my.css.example");
        HttpResponse<String> other = http.send(HttpRequest.newBuilder(health).header("Origin", "https://elsewhere.example").build(),
                HttpResponse.BodyHandlers.ofString());
        assertThat(other.statusCode()).isEqualTo(403);
        assertThat(other.headers().firstValue("Access-Control-Allow-Origin")).isEmpty();
        // the same rule for the site's files
        URI page = URI.create("http://127.0.0.1:" + port + "/index.html");
        assertThat(http.send(HttpRequest.newBuilder(page).header("Origin", "https://elsewhere.example").build(),
                HttpResponse.BodyHandlers.ofString()).statusCode()).isEqualTo(403);
    }

    @Test
    void aCallIsEndedAtOnce() throws Exception {
        TestBrowser browser = TestBrowser.open("ws://127.0.0.1:" + port + "/ws", "Origin", "https://my.css.example");
        assertThat(browser.closed.get(10, TimeUnit.SECONDS)).isEqualTo(1013);
    }

    @Test
    void aPageFromElsewhereMayNotConnect() throws Exception {
        try {
            TestBrowser.open("ws://127.0.0.1:" + port + "/ws", "Origin", "https://elsewhere.example");
        } catch (ExecutionException refused) {
            assertThat(refused.getCause()).isInstanceOf(WebSocketHandshakeException.class);
            assertThat(((WebSocketHandshakeException) refused.getCause()).getResponse().statusCode()).isEqualTo(403);
            return;
        }
        throw new AssertionError("connected from a foreign origin");
    }
}
