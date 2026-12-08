"""Лаб 12: Flask + GraphQL + Neo4j (AuraDB / Desktop).

Холболтын мэдээллийг орчны хувьсагчаас уншина:
  NEO4J_URI       жишээ: neo4j+s://xxxxxxxx.databases.neo4j.io  (Desktop: bolt://localhost:7687)
  NEO4J_USER      жишээ: neo4j
  NEO4J_PASSWORD  AuraDB-ийн credentials файлд байгаа нууц үг
"""
import os

from ariadne import QueryType, ObjectType, gql, graphql_sync, make_executable_schema
from ariadne.explorer import ExplorerGraphiQL
from flask import Flask, jsonify, request
from flask_cors import CORS
from neo4j import GraphDatabase

try:  # локал дээр .env файлаас уншина (Render дээр шаардлагагүй)
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.environ.get("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))


def run(cypher, **params):
    with driver.session() as session:
        return [r.data() for r in session.run(cypher, **params)]


type_defs = gql("""
    type Movie {
        title: String
        tagline: String
        released: Int
        actors: [Person]
    }

    type Person {
        name: String
        born: Int
        movies: [Movie]
    }

    type ActedIn {
        person: Person
        movie: Movie
        roles: [String]
    }

    type Query {
        "Бүх кино. releasedSince: тухайн оноос хойш (тэр оныг оруулаад)"
        movies(title: String, releasedSince: Int): [Movie]
        "Бүх хүн (жүжигчин)"
        people(name: String): [Person]
        "(:Person)-[:ACTED_IN]->(:Movie) холбоосууд"
        actedIn(movieTitle: String, personName: String, limit: Int = 50): [ActedIn]
        "AuraDB дахь киноны тоо"
        movieCount: Int
    }
""")

query = QueryType()
movie = ObjectType("Movie")
person = ObjectType("Person")


@query.field("movies")
def resolve_movies(*_, title=None, releasedSince=None):
    return run(
        """
        MATCH (m:Movie)
        WHERE ($title IS NULL OR m.title = $title)
          AND ($since IS NULL OR m.released >= $since)
        RETURN m.title AS title, m.tagline AS tagline, m.released AS released
        ORDER BY m.released, m.title
        """,
        title=title, since=releasedSince,
    )


@query.field("people")
def resolve_people(*_, name=None):
    return run(
        """
        MATCH (p:Person)
        WHERE $name IS NULL OR p.name = $name
        RETURN p.name AS name, p.born AS born
        ORDER BY p.name
        """,
        name=name,
    )


@query.field("actedIn")
def resolve_acted_in(*_, movieTitle=None, personName=None, limit=50):
    rows = run(
        """
        MATCH (p:Person)-[r:ACTED_IN]->(m:Movie)
        WHERE ($movie IS NULL OR m.title = $movie)
          AND ($person IS NULL OR p.name = $person)
        RETURN p.name AS name, p.born AS born,
               m.title AS title, m.tagline AS tagline, m.released AS released,
               r.roles AS roles
        ORDER BY m.title, p.name
        LIMIT $limit
        """,
        movie=movieTitle, person=personName, limit=limit,
    )
    return [
        {
            "person": {"name": r["name"], "born": r["born"]},
            "movie": {"title": r["title"], "tagline": r["tagline"], "released": r["released"]},
            "roles": r["roles"],
        }
        for r in rows
    ]


@query.field("movieCount")
def resolve_movie_count(*_):
    return run("MATCH (m:Movie) RETURN count(m) AS c")[0]["c"]


@movie.field("actors")
def resolve_movie_actors(obj, *_):
    return run(
        "MATCH (p:Person)-[:ACTED_IN]->(:Movie {title: $t}) "
        "RETURN p.name AS name, p.born AS born ORDER BY p.name",
        t=obj["title"],
    )


@person.field("movies")
def resolve_person_movies(obj, *_):
    return run(
        "MATCH (:Person {name: $n})-[:ACTED_IN]->(m:Movie) "
        "RETURN m.title AS title, m.tagline AS tagline, m.released AS released "
        "ORDER BY m.released",
        n=obj["name"],
    )


schema = make_executable_schema(type_defs, query, movie, person)

app = Flask(__name__)
CORS(app)
explorer_html = ExplorerGraphiQL().html(None)


@app.get("/")
def index():
    return jsonify(status="ok", graphql="/graphql")


@app.get("/graphql")
def graphql_explorer():
    return explorer_html, 200


@app.post("/graphql")
def graphql_server():
    success, result = graphql_sync(
        schema, request.get_json(silent=True) or {}, context_value={"request": request},
        debug=app.debug,
    )
    return jsonify(result), (200 if success else 400)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 3000)), debug=True)
