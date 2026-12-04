package ch.cassie.voicebot;

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.ZonedDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Collections;
import java.util.Enumeration;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletRequestWrapper;
import jakarta.servlet.http.HttpServletResponse;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.MediaType;
import org.springframework.http.MediaTypeFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.servlet.resource.ResourceHttpRequestHandler;
import org.springframework.web.util.UriUtils;

/**
 * Serves the built Angular site (the myCSS mockups and the {@code <css-voicebot>} element) from a folder.
 *
 * <p>A folder answers with its {@code index.html}; without the closing slash it redirects to the address with
 * one, so the relative links of the page resolve. Anything else that is missing is a 404 (the page 404.html
 * of the site, if it has one). Conditional and range
 * requests (a phone asking for part of a recording) are answered by the Spring handler this class extends.
 */
@Component
class SiteHandler extends ResourceHttpRequestHandler {

    private static final Logger log = LoggerFactory.getLogger(SiteHandler.class);
    /** Types the browser is strict about, and the ones the site uses; the rest comes from Spring's list. */
    private static final Map<String, MediaType> TYPES = Map.ofEntries(
            Map.entry("html", MediaType.parseMediaType("text/html")),
            Map.entry("js", MediaType.parseMediaType("text/javascript")),
            Map.entry("mjs", MediaType.parseMediaType("text/javascript")),
            Map.entry("css", MediaType.parseMediaType("text/css")),
            Map.entry("json", MediaType.APPLICATION_JSON),
            Map.entry("wasm", MediaType.parseMediaType("application/wasm")),
            Map.entry("svg", MediaType.parseMediaType("image/svg+xml")),
            Map.entry("wav", MediaType.parseMediaType("audio/x-wav")),
            Map.entry("md", MediaType.parseMediaType("text/markdown")),
            Map.entry("woff2", MediaType.parseMediaType("font/woff2")));

    private final Path site;

    SiteHandler(VoicebotProperties settings) {
        this.site = Path.of(settings.siteDir()).toAbsolutePath().normalize();
        setLocations(List.of(new FileSystemResource(site.toString() + "/")));
        setEtagGenerator(SiteHandler::etag);
        if (!Files.isRegularFile(site.resolve("index.html"))) {
            log.warn("No site at {}: build it with `npm run build` in src/mycss-mock", site);
        }
    }

    @Override
    public void handleRequest(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        if (!"GET".equals(request.getMethod()) && !"HEAD".equals(request.getMethod())) {
            response.setStatus(HttpServletResponse.SC_METHOD_NOT_ALLOWED);
            response.setHeader("Allow", "GET, HEAD");
            return;
        }
        Path found = find(request);
        if (found != null && Files.isDirectory(found)) {
            if (Files.isRegularFile(found.resolve("index.html")) && !request.getRequestURI().endsWith("/")) {
                // The address is written anew from the folder that was found, never copied from the request:
                // "//mobile" would otherwise send the browser to a host called "mobile".
                String folder = site.relativize(found).toString().replace(File.separatorChar, '/');
                String query = request.getQueryString();
                response.setStatus(HttpServletResponse.SC_TEMPORARY_REDIRECT);
                response.setContentLength(0);
                response.setHeader("Location", "/" + UriUtils.encodePath(folder, StandardCharsets.UTF_8) + "/"
                        + (query == null ? "" : "?" + query));
                return;
            }
        }
        Path file = file(found);
        if (file == null) {
            notFound(request, response);
            return;
        }
        // "Send me the rest, if it is still the file I have a part of": after a rebuild it is not, and the whole
        // new file goes out instead of a piece of it.
        String ifRange = request.getHeader("If-Range");
        if (ifRange != null && request.getHeader("Range") != null && !isCurrent(ifRange, file)) {
            request = withoutRange(request);
        }
        super.handleRequest(request, response);
    }

    private static boolean isCurrent(String ifRange, Path file) {
        try {
            if (ifRange.equals(etag(new FileSystemResource(file)))) {
                return true;
            }
            long theirs = ZonedDateTime.parse(ifRange, DateTimeFormatter.RFC_1123_DATE_TIME).toEpochSecond();
            return theirs == Files.getLastModifiedTime(file).toMillis() / 1000;
        } catch (IOException | RuntimeException e) {  // neither this file's ETag nor a date
            return false;
        }
    }

    private static HttpServletRequest withoutRange(HttpServletRequest request) {
        return new HttpServletRequestWrapper(request) {
            @Override
            public String getHeader(String name) {
                return "Range".equalsIgnoreCase(name) ? null : super.getHeader(name);
            }

            @Override
            public Enumeration<String> getHeaders(String name) {
                return "Range".equalsIgnoreCase(name) ? Collections.emptyEnumeration() : super.getHeaders(name);
            }

            @Override
            public Enumeration<String> getHeaderNames() {
                List<String> names = Collections.list(super.getHeaderNames());
                names.removeIf("Range"::equalsIgnoreCase);
                return Collections.enumeration(names);
            }
        };
    }

    @Override
    protected Resource getResource(HttpServletRequest request) {
        Path file = file(find(request));
        return file == null ? null : new FileSystemResource(file);
    }

    @Override
    protected MediaType getMediaType(HttpServletRequest request, Resource resource) {
        String name = resource.getFilename() == null ? "" : resource.getFilename();
        int dot = name.lastIndexOf('.');
        MediaType type = dot < 0 ? null : TYPES.get(name.substring(dot + 1).toLowerCase(Locale.ROOT));
        if (type == null) {
            type = MediaTypeFactory.getMediaType(name).orElse(MediaType.APPLICATION_OCTET_STREAM);
        }
        // Text is UTF-8; without the charset a browser would guess.
        return "text".equals(type.getType()) && type.getCharset() == null
                ? new MediaType(type, StandardCharsets.UTF_8) : type;
    }

    /** The file or folder a request names, or null when it is missing or outside the site. */
    private Path find(HttpServletRequest request) {
        try {
            String path = UriUtils.decode(request.getRequestURI(), StandardCharsets.UTF_8);
            if (path.indexOf('\0') >= 0 || path.indexOf('\\') >= 0) {
                return null;
            }
            Path found = site.resolve(path.replaceFirst("^/+", "")).normalize();
            return found.startsWith(site) && Files.exists(found) && inSite(found) ? found : null;
        } catch (RuntimeException e) {  // a path the file system cannot name, a broken percent sign
            return null;
        }
    }

    /** The file to send for what was found: the file itself, or the index page of a folder. */
    private Path file(Path found) {
        if (found == null) {
            return null;
        }
        if (Files.isDirectory(found)) {
            found = found.resolve("index.html");
        }
        return Files.isRegularFile(found) && inSite(found) ? found : null;
    }

    /** Whether a path, with every link in it followed, is still inside the site: a link out of it is not served. */
    private boolean inSite(Path path) {
        try {
            return path.toRealPath().startsWith(site.toRealPath());
        } catch (IOException e) {
            return false;
        }
    }

    private void notFound(HttpServletRequest request, HttpServletResponse response) throws IOException {
        response.setStatus(HttpServletResponse.SC_NOT_FOUND);
        Path page = site.resolve("404.html");
        if (Files.isRegularFile(page) && inSite(page)) {
            response.setContentType("text/html; charset=utf-8");
            if ("GET".equals(request.getMethod())) {
                Files.copy(page, response.getOutputStream());
            }
            return;
        }
        byte[] body = "{\"detail\":\"Not Found\"}".getBytes(StandardCharsets.UTF_8);
        response.setContentType("application/json");
        response.setContentLength(body.length);
        if ("GET".equals(request.getMethod())) {
            response.getOutputStream().write(body);
        }
    }

    /** Changes when the file is rebuilt: its time and size. */
    private static String etag(Resource resource) {
        try {
            return "\"" + Long.toHexString(resource.lastModified()) + "-" + Long.toHexString(resource.contentLength()) + "\"";
        } catch (IOException e) {
            return null;
        }
    }
}
