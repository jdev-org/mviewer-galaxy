import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.net.InetAddress;
import java.net.URI;
import java.net.UnknownHostException;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Base64;
import java.util.LinkedHashMap;
import java.util.Map;
import javax.xml.XMLConstants;
import javax.xml.parsers.DocumentBuilderFactory;
import javax.xml.transform.TransformerFactory;
import javax.xml.transform.dom.DOMSource;
import javax.xml.transform.stream.StreamResult;
import org.w3c.dom.Document;
import org.w3c.dom.Element;

/** Connects the Docker GeoServer catalogue to the GALAXY_USERNAME application database. */
class ConfigurePostgis {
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
            // REST errors may contain SQL credentials: do not print response bodies.
            throw new IllegalStateException("GeoServer REST HTTP " + response.statusCode()
                    + "; check administrator credentials, PostGIS access and server logs.");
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

    private static Element child(Element parent, String name) {
        for (var node = parent.getFirstChild(); node != null; node = node.getNextSibling()) {
            if (node instanceof Element element && element.getTagName().equals(name)) return element;
        }
        Element element = parent.getOwnerDocument().createElement(name);
        parent.appendChild(element);
        return element;
    }

    /**
     * Creates or updates the workspace and datastore, then checks the PostGIS connection.
     * REST writes are sequential: a failure does not restore the previous catalogue.
     */
    private static void configure() throws Exception {
        // Disabling this task leaves existing workspaces and datastores in place.
        if (!env("GEOSERVER_POSTGIS_ENABLED", "true").equals("true")) return;
        // Skip configuration only when DNS cannot resolve the optional local service.
        // An unresolved external address must report a deployment error.
        String host = env("GEOSERVER_POSTGIS_HOST", "postgres");
        try {
            InetAddress.getByName(host);
        } catch (UnknownHostException error) {
            if (!host.equals("postgres")) throw error;
            // The GeoServer profile can start without the local PostgreSQL service.
            System.out.println("PostGIS catalogue skipped: local postgres service is absent.");
            return;
        }

        // Names are included in REST paths; restrict their format before building URLs.
        String workspace = env("GEOSERVER_WORKSPACE", "donnessig");
        String datastore = env("GEOSERVER_DATASTORE", "postgis");
        if (!workspace.matches("[a-zA-Z][a-zA-Z0-9_-]{0,62}")
                || !datastore.matches("[a-zA-Z][a-zA-Z0-9_-]{0,62}")) {
            throw new IllegalArgumentException("Invalid workspace or datastore name.");
        }

        // Share GALAXY_* credentials with PostgreSQL initialization without using
        // the cluster superuser account for the GeoServer connection.
        Map<String, String> desired = new LinkedHashMap<>();
        desired.put("dbtype", "postgis");
        desired.put("host", host);
        desired.put("port", env("GEOSERVER_POSTGIS_PORT", "5432"));
        desired.put("database", env("GALAXY_DATABASE", "donneessig"));
        desired.put("schema", env("GEOSERVER_POSTGIS_SCHEMA", "public"));
        desired.put("user", env("GALAXY_USERNAME", "usersig"));
        desired.put("passwd", required("GALAXY_PASSWORD"));

        // REST credentials manage the catalogue and are separate from the SQL credentials above.
        // The bootstrap account allows initial configuration before it is replaced.
        base = env("GEOSERVER_POSTGIS_REST_URL", "http://geoserver:8080/geoserver")
                .replaceAll("/+$", "") + "/rest/";
        authorization = credentials(env("GEOSERVER_ADMIN_USER", "admin"),
                env("GEOSERVER_ADMIN_PASSWORD", ""));
        var probe = request("about/version.xml", "GET", null);
        if (probe.statusCode() == 401 || probe.statusCode() == 403) {
            authorization = credentials(env("GEOSERVER_BOOTSTRAP_ADMIN_USER", "admin"),
                    required("GEOSERVER_BOOTSTRAP_ADMIN_PASSWORD"));
            successful(request("about/version.xml", "GET", null));
        } else {
            successful(probe);
        }

        // Reuse an existing workspace to preserve its contents.
        String workspacePath = "workspaces/" + workspace;
        Document ws = xml("<workspace/>".getBytes(StandardCharsets.UTF_8));
        child(ws.getDocumentElement(), "name").setTextContent(workspace);
        var existingWorkspace = request(workspacePath + ".xml", "GET", null);
        if (existingWorkspace.statusCode() == 404) {
            successful(request("workspaces", "POST", serialize(ws)));
        } else {
            successful(existingWorkspace);
        }
        // Preserve the default workspace of an already configured catalogue.
        var defaultWorkspace = request("workspaces/default.xml", "GET", null);
        if (defaultWorkspace.statusCode() == 404) {
            successful(request("workspaces/default.xml", "PUT", serialize(ws)));
        } else {
            successful(defaultWorkspace);
        }

        // Start from the existing document to preserve settings not managed by this task.
        String storePath = workspacePath + "/datastores/" + datastore;
        var existing = request(storePath + ".xml", "GET", null);
        boolean create = existing.statusCode() == 404;
        Document store = create ? xml("<dataStore/>".getBytes(StandardCharsets.UTF_8))
                : xml(successful(existing));
        Element root = store.getDocumentElement();
        child(root, "name").setTextContent(datastore);
        child(root, "enabled").setTextContent("true");
        Element parameters = child(root, "connectionParameters");
        // Update managed parameters in place and add only missing entries.
        for (var entry : desired.entrySet()) {
            Element parameter = null;
            for (var node = parameters.getFirstChild(); node != null; node = node.getNextSibling()) {
                if (node instanceof Element candidate && candidate.getAttribute("key").equals(entry.getKey())) {
                    parameter = candidate;
                    break;
                }
            }
            if (parameter == null) {
                parameter = store.createElement("entry");
                parameter.setAttribute("key", entry.getKey());
                parameters.appendChild(parameter);
            }
            parameter.setTextContent(entry.getValue());
        }
        // Rewrite the password too: REST returns it encrypted, preventing direct comparison.
        successful(request(create ? workspacePath + "/datastores" : storePath + ".xml",
                create ? "POST" : "PUT", serialize(store)));
        // Listing available feature types forces a real JDBC connection without publishing a layer.
        // The catalogue has already been saved: a connection error does not roll it back.
        successful(request(storePath + "/featuretypes.xml?list=available", "GET", null));
        System.out.println("GeoServer PostGIS datastore configured and connection verified.");
    }

    public static void main(String[] args) {
        try {
            configure();
        } catch (IllegalArgumentException | IllegalStateException error) {
            System.err.println("GeoServer PostGIS configuration failed: " + error.getMessage());
            System.exit(1);
        } catch (Exception error) {
            // Network or XML exceptions may include sensitive data; keep the message generic.
            System.err.println("GeoServer PostGIS configuration failed; check services and server logs.");
            System.exit(1);
        }
    }
}
