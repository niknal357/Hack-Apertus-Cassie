package ch.cassie.voicebot;

import static org.assertj.core.api.Assertions.assertThat;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

import ch.cassie.pipeline.FakePipeline;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ConfigurableApplicationContext;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

/** The backend as the browser sees it, with a stand-in for the Python pipeline behind it. */
@SpringBootTest(classes = VoicebotApiApplication.class, webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = {"server.address=127.0.0.1", "voicebot.max-message-bytes=8000000"})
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
