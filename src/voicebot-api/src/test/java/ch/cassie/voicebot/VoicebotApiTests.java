package ch.cassie.voicebot;

import static org.assertj.core.api.Assertions.assertThat;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

import ch.cassie.pipeline.FakePipeline;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ConfigurableApplicationContext;
import org.springframework.http.HttpHeaders;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

/**
 * The backend as the browser sees it, with a stand-in for the Python pipeline behind it. The ping interval stays
 * the default (20 s) here: a short one can end a busy call with 4500 before the test sees what it waits for.
 * {@link PingTests} checks the pings with a short interval.
 */
@SpringBootTest(classes = VoicebotApiApplication.class, webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = {"server.address=127.0.0.1", "voicebot.max-message-bytes=8000000",
                "voicebot.identity-header=X-Airlock-Customer"})
class VoicebotApiTests {

    private static ConfigurableApplicationContext pipeline;
    private static Path site;

    @Value("${local.server.port}")
    int port;

    private final HttpClient http = HttpClient.newBuilder().followRedirects(HttpClient.Redirect.NEVER).build();

    @DynamicPropertySource
    static void settings(DynamicPropertyRegistry registry) throws Exception {
        pipeline = FakePipeline.start();
        site = Files.createTempDirectory("site");
        Files.writeString(site.resolve("index.html"), "<h1>start</h1>");
        Files.createDirectories(site.resolve("mobile"));
        Files.writeString(site.resolve("mobile/index.html"), "<h1>app</h1>");
        Files.writeString(site.resolve("mobile/main.js"), "export {}");
        Files.writeString(site.resolve("mobile/styles.css"), "body{}");
        Files.writeString(site.resolve("mobile/data.json"), "{}");
        Files.createDirectories(site.resolve("assets/onnx"));
        Files.write(site.resolve("assets/onnx/ort.wasm"), new byte[] {0, 97, 115, 109});
        Files.writeString(site.resolve("assets/onnx/ort.mjs"), "export {}");
        Files.write(site.resolve("assets/model.onnx"), new byte[100]);
        Files.writeString(site.resolve("welcome.wav"), "0123456789");
        Files.writeString(site.getParent().resolve("outside.txt"), "not part of the site");
        Files.createSymbolicLink(site.resolve("link.txt"), site.getParent().resolve("outside.txt"));
        Files.createSymbolicLink(site.resolve("linked"), site.getParent());
        registry.add("voicebot.pipeline-url",
                () -> "http://127.0.0.1:" + pipeline.getEnvironment().getProperty("local.server.port"));
        registry.add("voicebot.site-dir", site::toString);
    }

    @AfterAll
    static void stop() {
        pipeline.close();
    }

    private HttpResponse<String> get(String path, String... header) throws Exception {
        HttpRequest.Builder ask = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path));
        for (int i = 0; i + 1 < header.length; i += 2) {
            ask.header(header[i], header[i + 1]);
        }
        return http.send(ask.build(), HttpResponse.BodyHandlers.ofString());
    }

    private static String type(HttpResponse<?> answer) {
        return answer.headers().firstValue("Content-Type").orElse("").replace(" ", "").toLowerCase();
    }

    private static String cache(HttpResponse<?> answer) {
        return answer.headers().firstValue("Cache-Control").orElse(null);
    }

    @Test
    void healthIsThePipelinesWithTheBackendNamed() throws Exception {
        HttpResponse<String> health = get("/api/health");
        assertThat(health.statusCode()).isEqualTo(200);
        assertThat(type(health)).startsWith("application/json");
        assertThat(health.body()).contains("\"status\":\"ok\"", "\"engine\":\"harness\"", "\"backend\":\"java\"");
        assertThat(cache(health)).isNull();
        assertThat(health.body()).contains("\"stt\"");
        // a page of another site learns that it can talk, nothing about this computer
        HttpResponse<String> elsewhere = get("/api/health", "Origin", "capacitor://localhost");
        assertThat(elsewhere.statusCode()).isEqualTo(200);
        assertThat(elsewhere.body()).contains("\"status\":\"ok\"", "\"backend\":\"java\"").doesNotContain("stt");
    }

    @Test
    void liveAsksNobodyAndReadyIsThePipelines() throws Exception {
        HttpResponse<String> live = get("/api/live");
        assertThat(live.statusCode()).isEqualTo(200);
        assertThat(live.body()).contains("\"status\":\"live\"", "\"backend\":\"java\"");

        HttpResponse<String> ready = get("/api/ready");
        assertThat(ready.statusCode()).isEqualTo(200);
        assertThat(ready.body()).contains("\"status\":\"ready\"", "\"checks\"", "\"backend\":\"java\"");
        FakePipeline.ready = false;
        try {
            HttpResponse<String> notReady = get("/api/ready");
            assertThat(notReady.statusCode()).isEqualTo(503);
            assertThat(notReady.body()).contains("\"status\":\"not_ready\"", "\"backend\":\"java\"");
        } finally {
            FakePipeline.ready = true;
        }
        // the health keeps its answer
        assertThat(get("/api/health").body()).contains("\"status\":\"ok\"");
    }

    @Test
    void readyWaitsALittleLongerForABusyPipeline() throws Exception {
        FakePipeline.readyDelayMs = 1200;
        try {
            assertThat(get("/api/ready").statusCode()).isEqualTo(200);
        } finally {
            FakePipeline.readyDelayMs = 0;
        }
    }

    @Test
    void thePipelineGetsTheCallsIdAndTheGatewaysCustomerOnly() throws Exception {
        // the gateway named the customer; the browser's own cookie, token and look-alike headers stay here
        TestBrowser browser = TestBrowser.open("ws://127.0.0.1:" + port + "/ws",
                "X-Airlock-Customer", "lea", "Cookie", "session=secret", "Authorization", "Bearer secret",
                "X-Voicebot-Call-Id", "chosen-by-the-browser");
        browser.next();
        HttpHeaders sent = FakePipeline.handshakes.getLast();
        assertThat(sent.getFirst("X-Voicebot-Profile-Token")).isEqualTo("lea");
        String callId = sent.getFirst("X-Voicebot-Call-Id");
        assertThat(sent.get("X-Voicebot-Call-Id")).hasSize(1);
        assertThat(UUID.fromString(callId).toString()).isEqualTo(callId);
        assertThat(sent.containsHeader("Cookie")).isFalse();
        assertThat(sent.containsHeader("Authorization")).isFalse();
        assertThat(sent.containsHeader("X-Airlock-Customer")).isFalse();
        browser.close();

        // without the gateway's header: an empty profile (anonymous, the browser's own profile is ignored), a new id
        TestBrowser anonymous = TestBrowser.open("ws://127.0.0.1:" + port + "/ws", "X-Voicebot-Profile-Token", "mallory");
        anonymous.next();
        HttpHeaders next = FakePipeline.handshakes.getLast();
        assertThat(next.get("X-Voicebot-Profile-Token")).containsExactly("");
        assertThat(next.getFirst("X-Voicebot-Call-Id")).isNotEqualTo(callId);
        anonymous.close();

        // a blank header from the gateway is anonymous too
        TestBrowser blank = TestBrowser.open("ws://127.0.0.1:" + port + "/ws", "X-Airlock-Customer", "  ");
        blank.next();
        assertThat(FakePipeline.handshakes.getLast().get("X-Voicebot-Profile-Token")).containsExactly("");
        blank.close();
    }

    @Test
    void pagesAndScriptsAreNeverStored() throws Exception {
        HttpResponse<String> start = get("/");
        assertThat(start.statusCode()).isEqualTo(200);
        assertThat(start.body()).isEqualTo("<h1>start</h1>");
        assertThat(type(start)).isEqualTo("text/html;charset=utf-8");
        assertThat(cache(start)).isEqualTo("no-store");

        assertThat(get("/mobile/").body()).isEqualTo("<h1>app</h1>");
        HttpResponse<String> script = get("/mobile/main.js");
        assertThat(type(script)).isEqualTo("text/javascript;charset=utf-8");
        assertThat(cache(script)).isEqualTo("no-store");
        assertThat(cache(get("/mobile/data.json"))).isEqualTo("no-store");
        assertThat(type(get("/mobile/data.json"))).isEqualTo("application/json");
    }

    @Test
    void stableFilesAreRevalidated() throws Exception {
        HttpResponse<String> styles = get("/mobile/styles.css");
        assertThat(type(styles)).isEqualTo("text/css;charset=utf-8");
        assertThat(cache(styles)).isEqualTo("no-cache");
        String etag = styles.headers().firstValue("ETag").orElseThrow();
        assertThat(get("/mobile/styles.css", "If-None-Match", etag).statusCode()).isEqualTo(304);

        assertThat(type(get("/assets/onnx/ort.wasm"))).isEqualTo("application/wasm");
        assertThat(type(get("/assets/onnx/ort.mjs"))).isEqualTo("text/javascript;charset=utf-8");
        assertThat(type(get("/assets/model.onnx"))).isEqualTo("application/octet-stream");
    }

    @Test
    void aPartOfARecordingCanBeAskedFor() throws Exception {
        HttpResponse<String> part = get("/welcome.wav", "Range", "bytes=2-5");
        assertThat(part.statusCode()).isEqualTo(206);
        assertThat(part.body()).isEqualTo("2345");
        assertThat(type(part)).isEqualTo("audio/x-wav");
    }

    @Test
    void aPartIsOnlySentOfTheFileTheBrowserAlreadyHas() throws Exception {
        String etag = get("/welcome.wav").headers().firstValue("ETag").orElseThrow();
        String date = get("/welcome.wav").headers().firstValue("Last-Modified").orElseThrow();
        assertThat(get("/welcome.wav", "Range", "bytes=2-5", "If-Range", etag).statusCode()).isEqualTo(206);
        assertThat(get("/welcome.wav", "Range", "bytes=2-5", "If-Range", date).statusCode()).isEqualTo(206);
        // the file was rebuilt since: the whole new one, not four bytes of it
        for (String stale : new String[] {"\"an-older-build\"", "Wed, 21 Oct 2015 07:28:00 GMT"}) {
            HttpResponse<String> whole = get("/welcome.wav", "Range", "bytes=2-5", "If-Range", stale);
            assertThat(whole.statusCode()).as(stale).isEqualTo(200);
            assertThat(whole.body()).as(stale).isEqualTo("0123456789");
        }
    }

    @Test
    void aFolderWithoutSlashRedirectsAndKeepsTheQuery() throws Exception {
        HttpResponse<String> answer = get("/mobile?dialect=zh");
        assertThat(answer.statusCode()).isEqualTo(307);
        assertThat(answer.headers().firstValue("Location")).hasValue("/mobile/?dialect=zh");
        // never to another host: "//mobile" names a host called "mobile" when copied into a redirect
        for (String path : new String[] {"//mobile", "///mobile?x=1", "//mobile/../mobile"}) {
            HttpResponse<String> again = get(path);
            if (again.statusCode() == 307) {
                assertThat(again.headers().firstValue("Location").orElseThrow()).as(path).startsWith("/mobile/");
            } else {
                assertThat(again.statusCode()).as(path).isIn(400, 404);
            }
        }
    }

    @Test
    void theSiteIsReadOnly() throws Exception {
        for (String path : new String[] {"/mobile", "/mobile/", "/mobile/main.js", "/nope"}) {
            HttpResponse<String> answer = http.send(HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + port + path))
                    .POST(HttpRequest.BodyPublishers.ofString("x")).build(), HttpResponse.BodyHandlers.ofString());
            assertThat(answer.statusCode()).as(path).isEqualTo(405);
        }
    }

    @Test
    void anotherSitesPageMayLoadTheElementsFiles() throws Exception {
        HttpResponse<String> model = get("/assets/model.onnx", "Origin", "capacitor://localhost");
        assertThat(model.statusCode()).isEqualTo(200);
        assertThat(model.headers().firstValue("Access-Control-Allow-Origin")).isPresent();
        assertThat(get("/assets/model.onnx").headers().firstValue("Access-Control-Allow-Origin")).isEmpty();
    }

    @Test
    void whatIsMissingOrOutsideTheSiteIsNotServed() throws Exception {
        HttpResponse<String> missing = get("/nope.html");
        assertThat(missing.statusCode()).isEqualTo(404);
        assertThat(missing.body()).isEqualTo("{\"detail\":\"Not Found\"}");
        assertThat(get("/assets/").statusCode()).isEqualTo(404);       // a folder without an index page
        assertThat(get("/api/unknown").statusCode()).isEqualTo(404);
        // also not through a link that leads out of the site
        for (String path : new String[] {"/../outside.txt", "/%2e%2e/outside.txt", "/mobile/..%2f..%2foutside.txt",
                "/..%5coutside.txt", "/mobile/../../outside.txt", "/link.txt", "/linked/outside.txt"}) {
            HttpResponse<String> answer = get(path);
            assertThat(answer.statusCode()).as(path).isIn(400, 404);
            assertThat(answer.body()).as(path).doesNotContain("not part of the site");
        }
    }

    @Test
    void messagesPassBothWaysUnchangedAndInOrder() throws Exception {
        TestBrowser browser = TestBrowser.open("ws://127.0.0.1:" + port + "/ws?dialect=zh&x=%C3%A4",
                "Cookie", "session=secret", "Authorization", "Bearer secret");
        assertThat(browser.next()).isEqualTo("{\"type\":\"ready\"}");
        // nothing of the browser's request goes on: no query, no cookie, no token
        assertThat(FakePipeline.queries).last().isEqualTo("null");
        assertThat(FakePipeline.headers).last().asString().doesNotContain("cookie").doesNotContain("authorization");

        for (int i = 0; i < 200; i++) {
            browser.send("{\"type\":\"client_log\",\"message\":\"" + i + " Grüezi 👋\"}");
        }
        for (int i = 0; i < 200; i++) {
            assertThat(browser.next()).isEqualTo("{\"type\":\"client_log\",\"message\":\"" + i + " Grüezi 👋\"}");
        }

        // a long question: megabytes of audio in one message, there and back
        String audio = "{\"type\":\"audio\",\"data\":\"" + "QUJDRMOkw7bDvA".repeat(300_000) + "é\"}";
        browser.send(audio);
        assertThat(browser.next()).isEqualTo(audio);
        // letters of two, three and four bytes across the borders of the pieces a message is passed on in
        String words = "{\"type\":\"client_log\",\"message\":\"" + "Grüezi 👋 € ".repeat(150_000) + "\"}";
        browser.send(words);
        assertThat(browser.next()).isEqualTo(words);
        browser.close();
    }

    @Test
    void theBrowserHangingUpEndsThePipelinesCall() throws Exception {
        TestBrowser browser = TestBrowser.open("ws://127.0.0.1:" + port + "/ws");
        browser.next();
        FakePipeline.hungUp = new CountDownLatch(1);
        browser.close();
        assertThat(FakePipeline.hungUp.await(10, TimeUnit.SECONDS)).isTrue();
        assertThat(FakePipeline.lastClose.getCode()).isEqualTo(1000);
    }

    @Test
    void thePipelineHangingUpEndsTheBrowsersCallWithItsCode() throws Exception {
        TestBrowser browser = TestBrowser.open("ws://127.0.0.1:" + port + "/ws");
        browser.next();
        browser.send("bye");
        assertThat(browser.closed.get(10, TimeUnit.SECONDS)).isEqualTo(4001);
    }

    @Test
    void aMessageOverTheLimitEndsTheCall() throws Exception {
        TestBrowser browser = TestBrowser.open("ws://127.0.0.1:" + port + "/ws");
        browser.next();
        try {
            browser.send("x".repeat(8_000_001));
        } catch (Exception e) {
            // the backend may hang up while the message is still being sent
        }
        assertThat(browser.closed.get(10, TimeUnit.SECONDS)).isEqualTo(1009);
    }

    @Test
    void lengthsAndCloseCodes() {
        assertThat(VoiceRelay.utf8Length("abc")).isEqualTo(3);
        assertThat(VoiceRelay.utf8Length("Grüezi 👋 €")).isEqualTo("Grüezi 👋 €".getBytes(java.nio.charset.StandardCharsets.UTF_8).length);
        assertThat(VoiceRelay.sendable(new org.springframework.web.socket.CloseStatus(1006)).getCode()).isEqualTo(1011);
        assertThat(VoiceRelay.sendable(new org.springframework.web.socket.CloseStatus(1005)).getCode()).isEqualTo(1000);
        assertThat(VoiceRelay.sendable(new org.springframework.web.socket.CloseStatus(4001, "x")).getCode()).isEqualTo(4001);
    }
}
