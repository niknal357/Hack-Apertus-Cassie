package ch.cassie.voicebot;

import jakarta.websocket.ContainerProvider;
import jakarta.websocket.WebSocketContainer;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.socket.client.standard.StandardWebSocketClient;
import org.springframework.web.socket.config.annotation.EnableWebSocket;
import org.springframework.web.socket.config.annotation.WebSocketConfigurer;
import org.springframework.web.socket.config.annotation.WebSocketHandlerRegistry;
import org.springframework.web.socket.server.standard.ServletServerContainerFactoryBean;

@Configuration
@EnableWebSocket
class VoiceSocketConfig implements WebSocketConfigurer {

    /**
     * Messages pass through in pieces of at most this size, so a long question (a megabyte of audio) or the
     * filler pack never has to fit into one buffer.
     */
    static final int PIECE_BYTES = 256 * 1024;

    private final VoicebotProperties settings;
    private final VoiceRelay relay;

    VoiceSocketConfig(VoicebotProperties settings, VoiceRelay relay) {
        this.settings = settings;
        this.relay = relay;
    }

    @Override
    public void registerWebSocketHandlers(WebSocketHandlerRegistry registry) {
        registry.addHandler(relay, "/ws").setAllowedOriginPatterns(settings.allowedOrigins().toArray(String[]::new));
    }

    /** The side the browser connects to. */
    @Bean
    static ServletServerContainerFactoryBean browserSockets() {
        ServletServerContainerFactoryBean container = new ServletServerContainerFactoryBean();
        container.setMaxTextMessageBufferSize(PIECE_BYTES);
        container.setMaxBinaryMessageBufferSize(PIECE_BYTES);
        return container;
    }

    /** The side that connects to the pipeline. */
    @Bean
    static StandardWebSocketClient pipelineSockets() {
        WebSocketContainer container = ContainerProvider.getWebSocketContainer();
        container.setDefaultMaxTextMessageBufferSize(PIECE_BYTES);
        container.setDefaultMaxBinaryMessageBufferSize(PIECE_BYTES);
        return new StandardWebSocketClient(container);
    }
}
