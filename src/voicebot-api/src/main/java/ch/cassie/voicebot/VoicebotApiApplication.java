package ch.cassie.voicebot;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

/**
 * The Java backend of the Cassie voicebot: the one address the browser talks to.
 *
 * <p>It serves the Angular site, answers {@code /api/health} and holds the WebSocket {@code /ws} of every
 * conversation. Speech-to-text, Apertus, the checks, the translator and the voice are the Python pipeline
 * behind it ({@code demo-one/backend}), which listens on this computer only.
 */
@SpringBootApplication
@ConfigurationPropertiesScan
public class VoicebotApiApplication {

    public static void main(String[] args) {
        SpringApplication.run(VoicebotApiApplication.class, args);
    }
}
