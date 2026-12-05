package ch.cassie.pipeline;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.CountDownLatch;

import org.springframework.boot.autoconfigure.EnableAutoConfiguration;
import org.springframework.boot.builder.SpringApplicationBuilder;
import org.springframework.context.ConfigurableApplicationContext;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.config.annotation.EnableWebSocket;
import org.springframework.web.socket.config.annotation.WebSocketConfigurer;
import org.springframework.web.socket.handler.TextWebSocketHandler;
import org.springframework.web.socket.server.standard.ServletServerContainerFactoryBean;

/**
 * Stands in for the Python pipeline in the tests: {@code /api/health} and a {@code /ws} that greets with
 * {@code ready}, answers every message with the same text, and hangs up with code 4001 on "bye". It lives in
 * a package of its own so that the backend under test does not pick it up as one of its parts.
 */
@Configuration(proxyBeanMethods = false)
@EnableAutoConfiguration
@EnableWebSocket
public class FakePipeline {

    public static final List<String> queries = new CopyOnWriteArrayList<>();
    public static final List<String> headers = new CopyOnWriteArrayList<>();
    public static volatile CountDownLatch hungUp = new CountDownLatch(1);
    public static volatile CloseStatus lastClose;

    public static ConfigurableApplicationContext start() {
        return new SpringApplicationBuilder(FakePipeline.class)
                .properties("server.port=0", "server.address=127.0.0.1", "spring.main.banner-mode=off").run();
    }

    @RestController
    static class Health {
        @GetMapping("/api/health")
        String health() {
            return "{\"status\":\"ok\",\"engine\":\"harness\",\"stt\":\"fake (local)\"}";
        }
    }

    @Bean
    ServletServerContainerFactoryBean sockets() {
        ServletServerContainerFactoryBean container = new ServletServerContainerFactoryBean();
        container.setMaxTextMessageBufferSize(32 * 1024 * 1024);
        return container;
    }

    @Bean
    WebSocketConfigurer pipelineSocket() {
        return registry -> registry.addHandler(new TextWebSocketHandler() {
            @Override
            public void afterConnectionEstablished(WebSocketSession session) throws Exception {
                queries.add(String.valueOf(session.getUri().getRawQuery()));
                headers.add(String.join(",", session.getHandshakeHeaders().headerNames()).toLowerCase());
                session.sendMessage(new TextMessage("{\"type\":\"ready\"}"));
            }

            @Override
            protected void handleTextMessage(WebSocketSession session, TextMessage message) throws Exception {
                if (message.getPayload().equals("bye")) {
                    session.close(new CloseStatus(4001, "pipeline says bye"));
                    return;
                }
                session.sendMessage(message);
            }

            @Override
            public void afterConnectionClosed(WebSocketSession session, CloseStatus status) {
                lastClose = status;
                hungUp.countDown();
            }
        }, "/ws").setAllowedOriginPatterns("*");
    }
}
