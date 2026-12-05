package ch.cassie.voicebot;

import static org.assertj.core.api.Assertions.assertThat;

import ch.cassie.pipeline.FakePipeline;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ConfigurableApplicationContext;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

/** The pings, with a short interval of their own so that the other tests never meet one. */
@SpringBootTest(classes = VoicebotApiApplication.class, webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = {"server.address=127.0.0.1", "voicebot.ping-interval=150ms"})
class PingTests {

    private static ConfigurableApplicationContext pipeline;

    @Value("${local.server.port}")
    int port;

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

    @Test
    void aSilentCallStaysOpen() throws Exception {
        TestBrowser browser = TestBrowser.open("ws://127.0.0.1:" + port + "/ws");
        browser.next();
        Thread.sleep(1200);  // eight ping intervals, each answered by the client
        assertThat(browser.closed).isNotDone();
        browser.send("{\"type\":\"client_log\",\"message\":\"still here\"}");
        assertThat(browser.next()).contains("still here");
        browser.close();
    }
}
