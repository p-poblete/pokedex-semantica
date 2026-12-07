# Apache Jena Fuseki (oficial de Apache, jar desde Maven Central) sobre Temurin 21.
FROM eclipse-temurin:21-jre
ARG FUSEKI_VERSION=6.3.0
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && apt-get clean \
    && mkdir -p /fuseki /fuseki-base/databases \
    && curl -fsSL -o /fuseki/fuseki-server.jar \
       https://repo1.maven.org/maven2/org/apache/jena/jena-fuseki-server/${FUSEKI_VERSION}/jena-fuseki-server-${FUSEKI_VERSION}.jar
ENV FUSEKI_BASE=/fuseki-base
COPY config.ttl /fuseki/config.ttl
WORKDIR /fuseki-base
EXPOSE 3030
CMD ["java", "-Xmx1g", "-jar", "/fuseki/fuseki-server.jar", "--config=/fuseki/config.ttl"]
