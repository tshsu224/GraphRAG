// STARLIGHT KINGDOM knowledge graph
MATCH (n) DETACH DELETE n;

CREATE (:Room {id: 'entrance', zh: '入口剪票口', en: 'Entrance Gate', isStart: true, clicksFromStart: 0, isDeadEnd: false, isOneWay: true});
CREATE (:Room {id: 'hall', zh: '大廳（中央廣場）', en: 'Main Hall', isStart: false, clicksFromStart: 1, isDeadEnd: false, isOneWay: false});
CREATE (:Room {id: 'coaster_room', zh: '雲霄飛車', en: 'Roller Coaster area', isStart: false, clicksFromStart: 2, isDeadEnd: false, isOneWay: false});
CREATE (:Room {id: 'ferris_room', zh: '摩天輪', en: 'Ferris Wheel area', isStart: false, clicksFromStart: 2, isDeadEnd: false, isOneWay: false});
CREATE (:Room {id: 'giftshop', zh: '城堡禮品中心', en: 'Castle Gift Shop', isStart: false, clicksFromStart: 2, isDeadEnd: false, isOneWay: false});
CREATE (:Room {id: 'bay', zh: '星光海灣', en: 'Starlight Bay', isStart: false, clicksFromStart: 3, isDeadEnd: false, isOneWay: false});
CREATE (:Tag:ImageTag {id: 't_ticket', zh: '票價表', en: 'ticket price table', hasButton: false});
CREATE (:Tag:WebTag {id: 't_web', zh: '樂園官網（票價、設施、吉祥物、禮品中心）', en: 'park website (prices, rides, mascot, gift shop)', hasButton: false, url: 'https://claude.ai/artifact/AGw2WRGoatu9trJV9oFEw8'});
CREATE (:Tag:PDFTag {id: 't_coaster_pdf', zh: '雲霄飛車遊玩須知（含免責聲明）', en: 'roller coaster ride rules (with disclaimer)', hasButton: false});
CREATE (:Tag:VideoTag {id: 't_coaster_video', zh: '雲霄飛車遊玩影片（搭乘畫面）', en: 'roller coaster ride video', hasButton: false});
CREATE (:Tag:PDFTag {id: 't_ferris_pdf', zh: '摩天輪遊玩須知', en: 'Ferris wheel ride rules', hasButton: false});
CREATE (:Tag:SingleTag {id: 't_shelf', zh: '貨架上的商品介紹', en: 'shelf product introduction', hasButton: true});
CREATE (:Tag:MultiTag {id: 't_list', zh: '米牢鼠系列商品清單', en: 'Mi-Lao-Shu product series list', hasButton: false});
CREATE (:Thing:TicketPrice {id: 'th_ticket', zh: '門票票價', en: 'ticket prices'});
CREATE (:Thing:Product {id: 'th_products', zh: '禮品中心商品', en: 'gift shop products'});
CREATE (:Thing:Facility {id: 'th_coaster', zh: '雲霄飛車', en: 'roller coaster'});
CREATE (:Thing:Facility {id: 'th_ferris', zh: '摩天輪', en: 'Ferris wheel'});

MATCH (a {id:'entrance'}), (b {id:'hall'}) CREATE (a)-[:HOTSPOT_TO]->(b);
MATCH (a {id:'entrance'}), (b {id:'t_ticket'}) CREATE (a)-[:HAS_TAG]->(b);
MATCH (a {id:'entrance'}), (b {id:'t_web'}) CREATE (a)-[:HAS_TAG]->(b);
MATCH (a {id:'hall'}), (b {id:'coaster_room'}) CREATE (a)-[:HOTSPOT_TO]->(b);
MATCH (a {id:'hall'}), (b {id:'ferris_room'}) CREATE (a)-[:HOTSPOT_TO]->(b);
MATCH (a {id:'hall'}), (b {id:'giftshop'}) CREATE (a)-[:HOTSPOT_TO]->(b);
MATCH (a {id:'coaster_room'}), (b {id:'hall'}) CREATE (a)-[:HOTSPOT_TO]->(b);
MATCH (a {id:'coaster_room'}), (b {id:'ferris_room'}) CREATE (a)-[:HOTSPOT_TO]->(b);
MATCH (a {id:'coaster_room'}), (b {id:'t_coaster_pdf'}) CREATE (a)-[:HAS_TAG]->(b);
MATCH (a {id:'coaster_room'}), (b {id:'t_coaster_video'}) CREATE (a)-[:HAS_TAG]->(b);
MATCH (a {id:'coaster_room'}), (b {id:'th_coaster'}) CREATE (a)-[:DEPICTS]->(b);
MATCH (a {id:'ferris_room'}), (b {id:'coaster_room'}) CREATE (a)-[:HOTSPOT_TO]->(b);
MATCH (a {id:'ferris_room'}), (b {id:'hall'}) CREATE (a)-[:HOTSPOT_TO]->(b);
MATCH (a {id:'ferris_room'}), (b {id:'bay'}) CREATE (a)-[:HOTSPOT_TO]->(b);
MATCH (a {id:'ferris_room'}), (b {id:'t_ferris_pdf'}) CREATE (a)-[:HAS_TAG]->(b);
MATCH (a {id:'ferris_room'}), (b {id:'th_ferris'}) CREATE (a)-[:DEPICTS]->(b);
MATCH (a {id:'giftshop'}), (b {id:'hall'}) CREATE (a)-[:HOTSPOT_TO]->(b);
MATCH (a {id:'giftshop'}), (b {id:'t_shelf'}) CREATE (a)-[:HAS_TAG]->(b);
MATCH (a {id:'giftshop'}), (b {id:'t_list'}) CREATE (a)-[:HAS_TAG]->(b);
MATCH (a {id:'bay'}), (b {id:'ferris_room'}) CREATE (a)-[:HOTSPOT_TO]->(b);
MATCH (a {id:'t_ticket'}), (b {id:'th_ticket'}) CREATE (a)-[:SHOWS_PRICE]->(b);
MATCH (a {id:'t_web'}), (b {id:'th_ticket'}) CREATE (a)-[:INTRODUCES]->(b);
MATCH (a {id:'t_web'}), (b {id:'th_products'}) CREATE (a)-[:INTRODUCES]->(b);
MATCH (a {id:'t_web'}), (b {id:'th_coaster'}) CREATE (a)-[:INTRODUCES]->(b);
MATCH (a {id:'t_web'}), (b {id:'th_ferris'}) CREATE (a)-[:INTRODUCES]->(b);
MATCH (a {id:'t_coaster_pdf'}), (b {id:'th_coaster'}) CREATE (a)-[:REGULATES]->(b);
MATCH (a {id:'t_coaster_video'}), (b {id:'th_coaster'}) CREATE (a)-[:SHOWS_RIDE]->(b);
MATCH (a {id:'t_ferris_pdf'}), (b {id:'th_ferris'}) CREATE (a)-[:REGULATES]->(b);
MATCH (a {id:'t_shelf'}), (b {id:'th_products'}) CREATE (a)-[:DESCRIBES]->(b);
MATCH (a {id:'t_list'}), (b {id:'th_products'}) CREATE (a)-[:LISTS]->(b);
MATCH (a {id:'th_ticket'}), (b {id:'entrance'}) CREATE (a)-[:APPEARS_IN {inferred: true}]->(b);
MATCH (a {id:'th_products'}), (b {id:'entrance'}) CREATE (a)-[:APPEARS_IN {inferred: true}]->(b);
MATCH (a {id:'th_products'}), (b {id:'giftshop'}) CREATE (a)-[:APPEARS_IN {inferred: true}]->(b);
MATCH (a {id:'th_coaster'}), (b {id:'entrance'}) CREATE (a)-[:APPEARS_IN {inferred: true}]->(b);
MATCH (a {id:'th_coaster'}), (b {id:'coaster_room'}) CREATE (a)-[:APPEARS_IN {inferred: true}]->(b);
MATCH (a {id:'th_ferris'}), (b {id:'entrance'}) CREATE (a)-[:APPEARS_IN {inferred: true}]->(b);
MATCH (a {id:'th_ferris'}), (b {id:'ferris_room'}) CREATE (a)-[:APPEARS_IN {inferred: true}]->(b);

// Example queries
// Farthest room (R1):
// MATCH (s:Room {isStart:true}), (r:Room) MATCH p = shortestPath((s)-[:HOTSPOT_TO*]->(r))
// RETURN r.en, length(p) AS clicks ORDER BY clicks DESC LIMIT 1;
// Rooms that talk about the roller coaster (2 hops):
// MATCH (r:Room)-[:HAS_TAG]->(t:Tag)-[]->(x:Facility {id:'th_coaster'}) RETURN r.en, t.en;
