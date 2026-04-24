#!/bin/bash
# Start Apache Jena Fuseki with in-memory /tourism dataset
# Usage: bash fuseki/start_fuseki.sh

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
JAVA="$PROJECT_ROOT/jdk/Contents/Home/bin/java"
FUSEKI_JAR="$SCRIPT_DIR/apache-jena-fuseki-5.3.0/fuseki-server.jar"

if [ ! -f "$JAVA" ]; then
  echo "ERROR: Java not found at $JAVA"
  echo "Run the setup steps in README.md first."
  exit 1
fi

echo "Starting Fuseki..."
echo "  Java:    $($JAVA -version 2>&1 | head -1)"
echo "  Dataset: /tourism  (in-memory, data resets on restart)"
echo "  UI:      http://localhost:3030"
echo "  SPARQL:  http://localhost:3030/tourism/sparql"
echo ""
echo "Press Ctrl+C to stop."
echo ""

cd "$SCRIPT_DIR/apache-jena-fuseki-5.3.0"
exec "$JAVA" -jar fuseki-server.jar --update --mem /tourism
