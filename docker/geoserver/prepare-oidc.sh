#!/bin/bash
set -euo pipefail

if [ "${GEOSERVER_OIDC_ENABLED:-true}" != true ]; then
    exit 0
fi

# The official image supplies its exact version and the download tools.
: "${GEOSERVER_VERSION:?GeoServer image version is required}"
for jar in /extensions/gs-sec-oidc-core-*.jar; do
    if [ -f "$jar" ] && [ "$(basename "$jar")" != "gs-sec-oidc-core-${GEOSERVER_VERSION}.jar" ]; then
        echo 'Use a separate extension directory for this GeoServer version.' >&2
        exit 1
    fi
done
marker="/extensions/.galaxy-sec-oidc-${GEOSERVER_VERSION}.sha256"
if [ -f "$marker" ] && (cd /extensions && sha256sum --status -c "$marker"); then
    exit 0
fi

workspace=$(mktemp -d)
trap 'rm -rf "$workspace"' EXIT
url="${GEOSERVER_OIDC_ARCHIVE_URL:-https://downloads.sourceforge.net/project/geoserver/GeoServer/${GEOSERVER_VERSION}/extensions/geoserver-${GEOSERVER_VERSION}-sec-oidc-plugin.zip}"
curl --fail --location --retry 3 --proto '=https' --proto-redir '=https' \
    --output "$workspace/oidc.zip" "$url"
mkdir "$workspace/jars"
unzip -q -j "$workspace/oidc.zip" '*.jar' -d "$workspace/jars"
if [ ! -f "$workspace/jars/gs-sec-oidc-core-${GEOSERVER_VERSION}.jar" ]; then
    echo 'The OIDC archive does not match the GeoServer image version.' >&2
    exit 1
fi

# Do not silently overwrite a different dependency supplied by another extension.
for jar in "$workspace"/jars/*.jar; do
    target="/extensions/$(basename "$jar")"
    if [ -f "$target" ] && ! cmp -s "$jar" "$target"; then
        echo "Conflicting extension library: $(basename "$jar")" >&2
        exit 1
    fi
done
cp "$workspace"/jars/*.jar /extensions/
(cd "$workspace/jars" && sha256sum ./*.jar) > "$marker"
echo "sec-oidc ${GEOSERVER_VERSION}: JARs prepared in the extension mount."
