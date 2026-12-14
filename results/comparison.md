# Traditional RAG vs GraphRAG: 5 questions

Mode: LLM answers by gemini-3.5-flash-lite.

| # | Question | Hops | RAG facts | GraphRAG facts | Better |
| --- | --- | --- | --- | --- | --- |
| 1 | What tags are in the Castle Gift Shop? | 1 hop | 1/2 | 2/2 | GraphRAG |
| 2 | Which rooms talk about the roller coaster, and through which tags? | 2 hops | 0/4 | 4/4 | GraphRAG |
| 3 | What is the farthest room from the entrance, and which tags can I open on the way? | multi-hop + path | 0/4 | 4/4 | GraphRAG |
| 4 | Which things appear in only one room? | inference (R3) + counting | 0/1 | 1/1 | GraphRAG |
| 5 | How do I get from Starlight Bay to the Castle Gift Shop? | multi-hop path | 2/2 | 2/2 | Tie |

## Answers and explanation

### Q1. What tags are in the Castle Gift Shop?

- **Traditional RAG** (1/2 facts; 1/2 needed chunks in top-3; answer by LLM): There is a Single tag in the Castle Gift Shop (城堡禮品中心) which contains a button for the shelf product introduction (貨架上的商品介紹).
- **GraphRAG** (2/2 facts; query type `room_info`; answer by LLM): The Castle Gift Shop (城堡禮品中心) has 2 tag(s): Single tag 'shelf product introduction' (貨架上的商品介紹); Multi tag 'Mi-Lao-Shu product series list' (米牢鼠系列商品清單).
- **Why:** Single hop, but the two tags sit in two separate chunks. GraphRAG reads both from the room's hasTag edges; RAG gets them only if similarity search ranks both chunks into its top-3.

### Q2. Which rooms talk about the roller coaster, and through which tags?

- **Traditional RAG** (0/4 facts; 1/3 needed chunks in top-3; answer by LLM): I don't know.
- **GraphRAG** (4/4 facts; query type `rooms_about_thing`; answer by LLM): Graph query result: 2 rooms talk about the roller coaster (雲霄飛車): Entrance Gate (入口剪票口) through the Web tag 'park website (prices, rides, mascot, gift shop)' (樂園官網（票價、設施、吉祥物、禮品中心）); Roller Coaster area (雲霄飛車) through the PDF tag 'roller coaster ride rules (with disclaimer)' (雲霄飛車遊玩須知（含免責聲明）) and the Video tag 'roller coaster ride video' (雲霄飛車遊玩影片（搭乘畫面）).
- **Why:** Needs Room -> Tag -> Thing across 3 chunks (website, ride rules, ride video). The website text says 'rides', not 'roller coaster'; GraphRAG still links it through Web tag -introduces-> roller coaster, and collects all three tags through talksAbout edges. RAG gets only what its top-3 search returns.

### Q3. What is the farthest room from the entrance, and which tags can I open on the way?

- **Traditional RAG** (0/4 facts; 3/9 needed chunks in top-3; answer by LLM): I don't know.
- **GraphRAG** (4/4 facts; query type `farthest`; answer by LLM): The farthest room is Starlight Bay (星光海灣), 3 clicks from the Entrance Gate (入口剪票口): Entrance Gate -> Main Hall -> Ferris Wheel area -> Starlight Bay. On the way, at the Entrance Gate (入口剪票口) you can open the Image tag 'ticket price table' (票價表) and the Web tag 'park website (prices, rides, mascot, gift shop)' (樂園官網（票價、設施、吉祥物、禮品中心）); at the Ferris Wheel area (摩天輪) you can open the PDF tag 'Ferris wheel ride rules' (摩天輪遊玩須知). Main Hall (大廳（中央廣場）) and Starlight Bay (星光海灣) have no tags.
- **Why:** The answer is computed, not written anywhere: it needs every room's hotspots (6 chunks) plus the tags on the path, far more than a top-3 retrieval returns. GraphRAG runs a shortest-path query (rule R1).

### Q4. Which things appear in only one room?

- **Traditional RAG** (0/1 facts; 1/7 needed chunks in top-3; answer by LLM): I don't know based on the provided context.
- **GraphRAG** (1/1 facts; query type `appears_once`; answer by LLM): The ticket prices (門票票價) appear in only one room, which is the Entrance Gate (入口剪票口).
- **Why:** Needs all 7 tags to count rooms per thing. GraphRAG uses the appearsIn facts inferred by rule R3; text retrieval sees only part of the tags, so it cannot tell 'only one'.

### Q5. How do I get from Starlight Bay to the Castle Gift Shop?

- **Traditional RAG** (2/2 facts; 2/3 needed chunks in top-3; answer by LLM): To get from Starlight Bay (星光海灣) to the Castle Gift Shop (城堡禮品中心), go from Starlight Bay (星光海灣) to the Ferris Wheel area (摩天輪). From the Ferris Wheel area (摩天輪), proceed to the Main Hall (大廳), and then continue to the Castle Gift Shop (城堡禮品中心).
- **GraphRAG** (2/2 facts; query type `path`; answer by LLM): From the Starlight Bay (星光海灣) to the Castle Gift Shop (城堡禮品中心) takes 3 click(s): Starlight Bay -> Ferris Wheel area -> Main Hall -> Castle Gift Shop.
- **Why:** Three rooms' hotspots must be chained in order. GraphRAG follows hotspotTo edges; RAG must find and chain three separate chunks.
