import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Base64;
import java.util.List;
import javax.xml.XMLConstants;
import javax.xml.parsers.DocumentBuilderFactory;
import javax.xml.transform.TransformerFactory;
import javax.xml.transform.dom.DOMSource;
import javax.xml.transform.stream.StreamResult;
import org.w3c.dom.Document;
import org.w3c.dom.Element;
import org.w3c.dom.Node;

/** Configure GeoServer 3 OIDC through REST using the JDK in the official image. */
class ConfigureOidc {
    private static final HttpClient HTTP = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(10)).build();
    private static String base;
    private static String authorization;

    private static String env(String name, String fallback) {
        String value = System.getenv(name);
        return value == null || value.isBlank() ? fallback : value;
    }

    private static String required(String name) {
        String value = env(name, "");
        if (value.isBlank()) throw new IllegalArgumentException("Missing variable: " + name);
        return value;
    }

    private static String credentials(String user, String password) {
        return "Basic " + Base64.getEncoder().encodeToString(
                (user + ":" + password).getBytes(StandardCharsets.UTF_8));
    }

    private static HttpResponse<byte[]> request(String path, String method, byte[] body) throws Exception {
        return HTTP.send(HttpRequest.newBuilder(URI.create(base + path))
                .timeout(Duration.ofSeconds(30))
                .header("Authorization", authorization)
                .header("Accept", "application/xml")
                .header("Content-Type", "application/xml")
                .method(method, body == null ? HttpRequest.BodyPublishers.noBody()
                        : HttpRequest.BodyPublishers.ofByteArray(body)).build(),
                HttpResponse.BodyHandlers.ofByteArray());
    }

    private static byte[] successful(HttpResponse<byte[]> response) {
        if (response.statusCode() < 200 || response.statusCode() >= 300) {
            throw new IllegalStateException("GeoServer REST HTTP " + response.statusCode()
                    + "; check sec-oidc JARs and the administrator credentials.");
        }
        return response.body();
    }

    private static Document xml(byte[] bytes) throws Exception {
        var factory = DocumentBuilderFactory.newInstance();
        factory.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
        factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD, "");
        factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_SCHEMA, "");
        return factory.newDocumentBuilder().parse(new ByteArrayInputStream(bytes));
    }

    private static byte[] serialize(Document document) throws Exception {
        var factory = TransformerFactory.newInstance();
        factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD, "");
        factory.setAttribute(XMLConstants.ACCESS_EXTERNAL_STYLESHEET, "");
        var output = new ByteArrayOutputStream();
        factory.newTransformer().transform(new DOMSource(document), new StreamResult(output));
        return output.toByteArray();
    }

    private static void set(Element root, String name, String value) {
        Element element = null;
        for (Node node = root.getFirstChild(); node != null; node = node.getNextSibling()) {
            if (node instanceof Element candidate && candidate.getTagName().equals(name)) {
                element = candidate;
                break;
            }
        }
        if (element == null) {
            element = root.getOwnerDocument().createElement(name);
            root.appendChild(element);
        }
        element.setTextContent(value);
    }

    private static void configure() throws Exception {
        base = env("GEOSERVER_OIDC_REST_URL", "http://geoserver:8080/geoserver") + "/rest/";
        String name = env("GEOSERVER_OIDC_FILTER_NAME", "keycloak");
        if (!name.matches("[a-zA-Z][a-zA-Z0-9_-]*")) {
            throw new IllegalArgumentException("Invalid OIDC filter name.");
        }
        authorization = credentials(env("GEOSERVER_ADMIN_USER", "admin"),
                env("GEOSERVER_ADMIN_PASSWORD", "geoserver"));
        var probe = request("security/filterchain/web", "GET", null);
        if (probe.statusCode() == 401 || probe.statusCode() == 403) {
            authorization = credentials(env("GEOSERVER_BOOTSTRAP_ADMIN_USER", "admin"),
                    required("GEOSERVER_BOOTSTRAP_ADMIN_PASSWORD"));
            successful(request("security/filterchain/web", "GET", null));
        } else {
            successful(probe);
        }

        String filterPath = "security/authfilters/" + name;
        var existing = request(filterPath, "GET", null);
        boolean create = existing.statusCode() == 404;
        Document filter = create ? null : xml(successful(existing));
        // GeoServer also represents a missing filter as HTTP 200 with <null/>.
        create = create || filter.getDocumentElement().getTagName().equals("null");
        if (create) {
            // The REST persister expects the configuration class, not the disk alias.
            filter = xml(("<org.geoserver.security.oauth2.config.GeoServerOAuth2LoginFilterConfig/>")
                    .getBytes(StandardCharsets.UTF_8));
        }
        Element root = filter.getDocumentElement();
        if (!List.of("oauth2LoginAuthentication",
                "org.geoserver.security.oauth2.config.GeoServerOAuth2LoginFilterConfig")
                .contains(root.getTagName())) {
            throw new IllegalStateException("The configured filter name belongs to another authenticator.");
        }
        String publicBase = required("GEOSERVER_OIDC_PUBLIC_URL").replaceAll("/+$", "");
        String issuer = required("GEOSERVER_OIDC_ISSUER").replaceAll("/+$", "");
        String backend = env("GEOSERVER_OIDC_BACKEND_ISSUER", issuer).replaceAll("/+$", "");
        String client = required("GEOSERVER_OIDC_CLIENT_ID");
        // GeoServer allocates the ID; supplying one would request an update.
        set(root, "name", name);
        set(root, "className", "org.geoserver.security.oauth2.login.GeoServerOAuth2LoginAuthenticationFilter");
        set(root, "oidcEnabled", "true");
        set(root, "oidcClientId", client);
        set(root, "oidcClientSecret", required("GEOSERVER_OIDC_CLIENT_SECRET"));
        set(root, "oidcUserNameAttribute", "preferred_username");
        set(root, "oidcScopes", "openid profile email roles");
        set(root, "baseRedirectUri", publicBase + "/");
        set(root, "oidcRedirectUri", publicBase + "/web/login/oauth2/code/" + name + "__oidc");
        set(root, "oidcAuthorizationUri", issuer + "/protocol/openid-connect/auth");
        set(root, "oidcTokenUri", backend + "/protocol/openid-connect/token");
        set(root, "oidcUserInfoUri", backend + "/protocol/openid-connect/userinfo");
        set(root, "oidcJwkSetUri", backend + "/protocol/openid-connect/certs");
        set(root, "oidcLogoutUri", issuer + "/protocol/openid-connect/logout");
        set(root, "oidcUsePKCE", "true");
        set(root, "oidcAuthenticationMethodPostSecret", "false");
        set(root, "oidcForceAuthorizationUriHttps", String.valueOf(issuer.startsWith("https://")));
        set(root, "oidcForceTokenUriHttps", String.valueOf(backend.startsWith("https://")));
        set(root, "disableSignatureValidation", "false");
        set(root, "enableResourceServerMode", "true");
        set(root, "validateTokenAudience", "true");
        set(root, "validateTokenAudienceClaimName", "aud");
        set(root, "validateTokenAudienceClaimValue", client);
        set(root, "roleSource", "IdToken");
        ((Element) root.getElementsByTagName("roleSource").item(0))
                .setAttribute("class", "org.geoserver.security.oauth2.config.OpenIdRoleSource");
        set(root, "tokenRolesClaim", "roles");
        set(root, "roleConverterString", "ADMIN=ROLE_ADMINISTRATOR;USERS=ROLE_USERS");
        set(root, "onlyExternalListedRoles", "true");
        set(root, "allowAdminLogin", "true");
        set(root, "enableRedirectAuthenticationEntryPoint", "false");
        set(root, "postLogoutRedirectUri", publicBase + "/web/");
        successful(request(create ? "security/authfilters" : filterPath,
                create ? "POST" : "PUT", serialize(filter)));

        // Keep local login, Basic authentication and existing anonymous access rules.
        for (String chain : List.of("web", "rest", "default")) {
            String path = "security/filterchain/" + chain;
            Document document = xml(successful(request(path, "GET", null)));
            Element filters = document.getDocumentElement();
            var nodes = filters.getElementsByTagName("filter");
            List<Element> stale = new ArrayList<>();
            Node anonymous = null;
            for (int i = 0; i < nodes.getLength(); i++) {
                Element node = (Element) nodes.item(i);
                if (node.getTextContent().equals(name)) stale.add(node);
                if (node.getTextContent().equals("anonymous")) anonymous = node;
            }
            for (Element node : stale) filters.removeChild(node);
            Element entry = document.createElement("filter");
            entry.setTextContent(name);
            filters.insertBefore(entry, anonymous);
            successful(request(path, "PUT", serialize(document)));
        }
        System.out.println("Keycloak OIDC configured for GeoServer; local administration preserved.");
    }

    public static void main(String[] args) {
        if (!env("GEOSERVER_OIDC_ENABLED", "true").equals("true")) return;
        try {
            configure();
        } catch (Exception error) {
            // REST responses can contain secrets: never print their bodies.
            System.err.println("GeoServer OIDC configuration failed: " + error.getMessage());
            System.exit(1);
        }
    }
}
