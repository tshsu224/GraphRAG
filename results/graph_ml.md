# Graph analysis: STARLIGHT KINGDOM

## Rooms (hotspot graph, 6 rooms, 11 hotspots)

| Room | Clicks from entrance | Betweenness | Hotspots in | Hotspots out |
| --- | --- | --- | --- | --- |
| Main Hall (大廳（中央廣場）) | 1 | 0.50 | 4 | 3 |
| Ferris Wheel area (摩天輪) | 2 | 0.35 | 3 | 3 |
| Entrance Gate (入口剪票口) | 0 | 0.00 | 0 | 1 |
| Roller Coaster area (雲霄飛車) | 2 | 0.00 | 2 | 2 |
| Castle Gift Shop (城堡禮品中心) | 2 | 0.00 | 1 | 1 |
| Starlight Bay (星光海灣) | 3 | 0.00 | 1 | 1 |

## Findings

- Only two rooms are bridges: Main Hall (大廳（中央廣場）) (0.50) and Ferris Wheel area (摩天輪) (0.35); every other room scores 0.
- Without the Ferris Wheel area, these rooms can no longer be reached: Starlight Bay (星光海灣).
- The entrance has 0 incoming hotspots: once visitors leave it they cannot return.
- Farthest room: Starlight Bay (星光海灣), 3 clicks.

## What-if: the team's improvement (add hall -> entrance, hall -> Starlight Bay)

- Farthest distance drops from 3 to 2 clicks.
- Entrance incoming hotspots: 0 -> 1.
- Betweenness after the change: Main Hall (大廳（中央廣場）) 0.72, Ferris Wheel area (摩天輪) 0.23, Entrance Gate (入口剪票口) 0.00.

## Communities on the full knowledge graph (Louvain, seed 42)

- Group 1: 城堡禮品中心 [Room], 大廳（中央廣場） [Room], 米牢鼠系列商品清單 [MultiTag], 貨架上的商品介紹 [SingleTag], 禮品中心商品 [Product]
- Group 2: 入口剪票口 [Room], 票價表 [ImageTag], 樂園官網（票價、設施、吉祥物、禮品中心） [WebTag], 門票票價 [TicketPrice]
- Group 3: 雲霄飛車 [Room], 雲霄飛車遊玩須知（含免責聲明） [PDFTag], 雲霄飛車遊玩影片（搭乘畫面） [VideoTag], 雲霄飛車 [Facility]
- Group 4: 星光海灣 [Room], 摩天輪 [Room], 摩天輪遊玩須知 [PDFTag], 摩天輪 [Facility]
