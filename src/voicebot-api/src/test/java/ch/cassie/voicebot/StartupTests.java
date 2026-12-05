package ch.cassie.voicebot;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.concurrent.TimeUnit;

import org.junit.jupiter.api.Test;
import org.springframework.boot.builder.SpringApplicationBuilder;
import org.springframework.context.ConfigurableApplicationContext;
import org.springframework.core.NestedExceptionUtils;

/** {@code voicebot.production=true}: the backend does not start open to every site. */
class StartupTests {

    private static ConfigurableApplicationContext start(String... settings) {
        String[] args = new String[settings.length + 3];
        args[0] = "--server.port=0";
        args[1] = "--server.address=127.0.0.1";
        args[2] = "--voicebot.pipeline-url=http://127.0.0.1:9";  // no pipeline needed
        System.arraycopy(settings, 0, args, 3, settings.length);
        return new SpringApplicationBuilder(VoicebotApiApplication.class).run(args);
    }

    @Test
    void productionWithAnyOriginDoesNotStart() {
        for (String[] settings : new String[][] {
                {"--voicebot.production=true"},  // the default is *
                {"--voicebot.production=true", "--voicebot.allowed-origins=https://my.css.example, *"}}) {
            assertThatThrownBy(() -> start(settings).close())
                    .satisfies(e -> assertThat(NestedExceptionUtils.getMostSpecificCause(e).getMessage())
                            .contains("voicebot.production=true", "voicebot.allowed-origins=*"));
        }
    }

    @Test
    void productionWithNamedOriginsStartsAndItsOwnPagesStillConnect() throws Exception {
        try (ConfigurableApplicationContext backend = start("--voicebot.production=true",
                "--voicebot.allowed-origins=https://my.css.example")) {
            String port = backend.getEnvironment().getProperty("local.server.port");
            // a page of the backend's own site: the handshake is accepted (then 1013, as there is no pipeline)
            TestBrowser own = TestBrowser.open("ws://127.0.0.1:" + port + "/ws", "Origin", "http://127.0.0.1:" + port);
            assertThat(own.closed.get(10, TimeUnit.SECONDS)).isEqualTo(1013);
            assertThat(own.closeReason).isEqualTo("voice pipeline unavailable");
        }
    }
}
