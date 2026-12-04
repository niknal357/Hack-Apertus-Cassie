package ch.cassie.voicebot;

import java.io.IOException;
import java.util.List;
import java.util.Map;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.core.Ordered;
import org.springframework.web.cors.CorsConfiguration;
import org.springframework.web.filter.OncePerRequestFilter;
import org.springframework.web.servlet.config.annotation.CorsRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;
import org.springframework.web.servlet.handler.SimpleUrlHandlerMapping;

@Configuration
class WebConfig implements WebMvcConfigurer {

    private final VoicebotProperties settings;

    WebConfig(VoicebotProperties settings) {
        this.settings = settings;
    }

    /**
     * A page that does not come from this backend's own site may ask for the health too: the myCSS app, whose
     * page is the app's own (an Ionic WebView) and names the backend with the element's {@code service-url}.
     * The same origins may open the WebSocket (VoiceSocketConfig).
     */
    @Override
    public void addCorsMappings(CorsRegistry registry) {
        registry.addMapping("/api/**").allowedMethods("GET", "HEAD")
                .allowedOriginPatterns(settings.allowedOrigins().toArray(String[]::new));
    }

    /**
     * The site answers whatever no other route does (the API and the WebSocket come first). A page of an allowed
     * origin may load its files from another site: the element's script and the speech detector's files, for a
     * host that names this backend with {@code service-url} instead of carrying them.
     */
    @Bean
    SimpleUrlHandlerMapping siteMapping(SiteHandler site) {
        CorsConfiguration files = new CorsConfiguration();
        files.setAllowedOriginPatterns(settings.allowedOrigins());
        files.setAllowedMethods(List.of("GET", "HEAD"));
        files.addAllowedHeader("*");
        SimpleUrlHandlerMapping mapping = new SimpleUrlHandlerMapping(Map.of("/**", site), Ordered.LOWEST_PRECEDENCE - 1);
        mapping.setCorsConfigurations(Map.of("/**", files));
        return mapping;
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
