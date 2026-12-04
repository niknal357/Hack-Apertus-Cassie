package ch.cassie.voicebot;

import java.io.IOException;
import java.util.Map;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.Ordered;
import org.springframework.web.filter.OncePerRequestFilter;
import org.springframework.web.servlet.handler.SimpleUrlHandlerMapping;

@Configuration
class WebConfig {

    /** The site answers whatever no other route does (the API and the WebSocket come first). */
    @Bean
    SimpleUrlHandlerMapping siteMapping(SiteHandler site) {
        return new SimpleUrlHandlerMapping(Map.of("/**", site), Ordered.LOWEST_PRECEDENCE - 1);
    }

    /**
     * Pages and scripts are never cached, so a phone always gets the current build after a rebuild (the site
     * names its scripts without a content hash: css-voicebot.js, main.js). Files with stable names (styles, the
     * speech detector's model and runtime, recordings) are asked for again each time and answered with 304.
     */
    @Bean
    OncePerRequestFilter freshPages() {
        return new OncePerRequestFilter() {
            @Override
            protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
                    throws ServletException, IOException {
                String path = request.getRequestURI();
                if (!"websocket".equalsIgnoreCase(request.getHeader("Upgrade"))) {
                    if (path.endsWith("/") || path.endsWith(".html") || path.endsWith(".js") || path.endsWith(".json")) {
                        response.setHeader("Cache-Control", "no-store");
                    } else if (!path.startsWith("/api/")) {
                        response.setHeader("Cache-Control", "no-cache");
                    }
                }
                chain.doFilter(request, response);
            }
        };
    }
}
