# STARLIGHT KINGDOM tour content (text corpus for the traditional RAG baseline)
# Source: Part 1 of the team document (room table and tag table), one chunk per table row.
# Derived answers (click counts, Part 3 answers) are left out on purpose, so both systems
# start from the same raw tour content. Chunks are separated by a line with "---".

[room-entrance] Room: Entrance Gate (入口剪票口), the starting room of the tour. Its hotspot leads to the Main Hall (大廳).
房間：入口剪票口（起點），可前往：大廳。
---
[room-hall] Room: Main Hall (大廳, central plaza). Its hotspots lead to the Roller Coaster area (雲霄飛車), the Ferris Wheel area (摩天輪) and the Castle Gift Shop (城堡禮品中心).
房間：大廳（中央廣場），可前往：雲霄飛車、摩天輪、城堡禮品中心。
---
[room-coaster] Room: Roller Coaster area (雲霄飛車). Its hotspots lead to the Main Hall (大廳) and the Ferris Wheel area (摩天輪).
房間：雲霄飛車，可前往：大廳、摩天輪。
---
[room-ferris] Room: Ferris Wheel area (摩天輪). Its hotspots lead to the Roller Coaster area (雲霄飛車), the Main Hall (大廳) and Starlight Bay (星光海灣).
房間：摩天輪，可前往：雲霄飛車、大廳、星光海灣。
---
[room-giftshop] Room: Castle Gift Shop (城堡禮品中心). Its hotspot leads to the Main Hall (大廳).
房間：城堡禮品中心，可前往：大廳。
---
[room-bay] Room: Starlight Bay (星光海灣). Its hotspot leads to the Ferris Wheel area (摩天輪).
房間：星光海灣，可前往：摩天輪。
---
[tag-ticket] Image tag in the Entrance Gate (入口剪票口): the ticket price table (票價表), showing the ticket prices.
Tag：Image，所在房間：入口剪票口，內容：票價表。
---
[tag-web] Web tag in the Entrance Gate (入口剪票口): the park website (樂園官網), which introduces ticket prices, rides, the mascot and the gift shop.
Tag：Web，所在房間：入口剪票口，內容：樂園官網（票價、設施、吉祥物、禮品中心）。
---
[tag-coaster-pdf] PDF tag in the Roller Coaster area (雲霄飛車): roller coaster ride rules, including a disclaimer (雲霄飛車遊玩須知，含免責聲明).
Tag：PDF，所在房間：雲霄飛車，內容：雲霄飛車遊玩須知（含免責聲明）。
---
[tag-coaster-video] Video tag in the Roller Coaster area (雲霄飛車): roller coaster ride video showing the ride (雲霄飛車遊玩影片，搭乘畫面).
Tag：Video，所在房間：雲霄飛車，內容：雲霄飛車遊玩影片（搭乘畫面）。
---
[tag-ferris-pdf] PDF tag in the Ferris Wheel area (摩天輪): Ferris wheel ride rules (摩天輪遊玩須知).
Tag：PDF，所在房間：摩天輪，內容：摩天輪遊玩須知。
---
[tag-shelf] Single tag with a button in the Castle Gift Shop (城堡禮品中心): shelf product introduction (貨架上的商品介紹).
Tag：Single（含按鈕），所在房間：城堡禮品中心，內容：貨架上的商品介紹。
---
[tag-list] Multi tag in the Castle Gift Shop (城堡禮品中心): Mi-Lao-Shu product series list (米牢鼠系列商品清單).
Tag：Multi，所在房間：城堡禮品中心，內容：米牢鼠系列商品清單。
