# Лаб 12 онлайн: Flask + GraphQL (Render.com) + Neo4j AuraDB

## 1. AuraDB Free үүсгэх
1. https://console.neo4j.io → **New instance → AuraDB Free**.
2. Гарч ирэх **credentials (.txt) файлыг татаж хадгал** (нууц үг дахин харагдахгүй).
3. Instance → **Query** цонх нээ.
4. Neo4j Desktop/Browser дээр `:play movies` гэж бичээд гарсан том `CREATE ...` скриптийг хуулж AuraDB-ийн Query цонхонд ажиллуул.
5. Шалгах: `MATCH (m:Movie) RETURN count(m)` → 38 гарна.

## 2. Локал дээр турших (заавал биш)
```powershell
cd lab12-graphql
python -m venv .venv; .venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env   # .env-д AuraDB-ийн URI, USER, PASSWORD-оо бич
python app.py            # http://localhost:3000/graphql
```

## 3. GitHub-д push хийх
`.env` болон credentials файл `.gitignore`-д орсон тул нууц үг GitHub-д гарахгүй.
```powershell
git init; git add .; git commit -m "Lab 12 GraphQL"
git branch -M main
git remote add origin https://github.com/<username>/lab12-graphql.git
git push -u origin main
```

## 4. Render.com дээр байршуулах
1. https://render.com → **New → Web Service** → GitHub repo-гоо сонго.
2. Build Command: `pip install -r requirements.txt`
3. Start Command: `gunicorn app:app`
4. **Environment**: `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD` (credentials файлаас), `PYTHON_VERSION=3.12.8`.
5. Deploy → `https://<нэр>.onrender.com` хаяг гарна. Free plan удаан унтдаг тул эхний хүсэлт ~1 минут хүлээнэ.

## 5. Postman
**New → GraphQL** → URL: `https://<нэр>.onrender.com/graphql` → Schema автоматаар уншигдана.
Query-нуудыг `postman_queries.graphql`-аас хуулна:
- `movieCount` – AuraDB дахь киноны тоо
- `movies(releasedSince: 2010) { title released }` – 3-р даалгавар
- `movies { title actors { name } }`, `people { name movies { title } }`, `actedIn { person movie roles }` – 4-р даалгавар
