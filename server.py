#!/usr/bin/env python3
"""
India Vlog Tracker v3.0
Run: python server.py
"""
import os, sys, json, socket, sqlite3, secrets, hmac, time, threading, webbrowser
from pathlib import Path
from functools import wraps

try:
    from flask import Flask, request, jsonify, render_template, g, session
except ImportError:
    print("\nRun: pip install flask\n")
    sys.exit(1)

BASE_FOLDER = str(Path.home() / "India Vlog")
SERVER_PORT = 5001
_APP_DIR = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).parent.resolve()
_ASSETS = Path(getattr(sys, '_MEIPASS', _APP_DIR))
DB_PATH = str(_APP_DIR / "data" / "tracker.db")

app = Flask(__name__, template_folder=str(_ASSETS / "templates"), static_folder=str(_ASSETS / "static"))
_DATA = _APP_DIR / "data"
_DATA.mkdir(exist_ok=True)
def private_value(name, length):
    path = _DATA / name
    if not path.exists():
        path.write_text(secrets.token_urlsafe(length), encoding='utf-8')
        try: os.chmod(path, 0o600)
        except OSError: pass
    return path.read_text(encoding='utf-8').strip()

SERVER_PIN = os.environ.get('VLOG_PIN') or private_value('login-code.txt', 18)
app.secret_key = private_value('session-key.txt', 48)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Strict')
app.config['MAX_CONTENT_LENGTH'] = 15 * 1024**3
_login_attempts = {}

# ═══════════════════════════════════════════════════════════════
#  ALL INDIA PLACES
# ═══════════════════════════════════════════════════════════════
INDIA_PLACES = {
 "Andhra Pradesh":{"cities":{
  "Visakhapatnam":["Araku Valley","Borra Caves","Rushikonda Beach","Kailasagiri Hill","Simhachalam Temple","Submarine Museum","Ramanayyapeta Beach","Yarada Beach","Bheemunipatnam Beach","Dolphin's Nose Lighthouse","Bojjanakonda Buddhist Site"],
  "Tirupati":["Tirumala Venkateswara Temple","Kapila Theertham","Silathoranam Natural Arch","Chandragiri Fort","Talakona Waterfalls","Srikalahasti Temple","Sri Kalyana Venkateswara Temple"],
  "Vijayawada":["Kanaka Durga Temple","Undavalli Caves","Bhavani Island","Prakasam Barrage","Mogalarajapuram Caves","Kondapalli Fort"],
  "Amaravati":["Amaravati Stupa","Amaravati Museum","Dhyana Buddha Statue"],
  "Lepakshi":["Lepakshi Temple","Hanging Pillar","Nandi Monolith","Nagalinga","Lepakshi Murals"],
  "Nagarjunasagar":["Nagarjunasagar Dam","Nagarjunakonda Island Museum","Ethipothala Waterfalls"],
  "Srisailam":["Mallikarjuna Jyotirlinga","Srisailam Dam","Tiger Reserve","Phaladhara Panchadhara"],
  "Nellore":["Pulicat Lake Bird Sanctuary","Nelapattu Bird Sanctuary","Udayagiri Fort"],
 }},
 "Arunachal Pradesh":{"cities":{
  "Tawang":["Tawang Monastery","Sela Pass","Bum La Pass","Nuranang Falls","Madhuri Lake","PT Tso Lake","War Memorial","Penga Teng Tso"],
  "Ziro":["Ziro Valley","Talley Valley Sanctuary","Apatani Village","Ziro Music Festival Ground","Kile Pakho"],
  "Pasighat":["Pasighat Ghat","Siang River Rafting","Kekar Monying Waterfall"],
  "Bomdila":["Bomdila Monastery","Eaglenest Wildlife Sanctuary","Sessa Orchid Sanctuary"],
  "Namdapha":["Namdapha National Park","Miao Village","Stilwell Road"],
  "Mechuka":["Mechuka Valley","Samten Yongcha Monastery","Siom River"],
  "Itanagar":["Ita Fort","Ganga Lake","Buddhist Temple","Jawaharlal Nehru Museum"],
 }},
 "Assam":{"cities":{
  "Guwahati":["Kamakhya Temple","Umananda Island Temple","Sankardev Kalakshetra","Pobitora Wildlife Sanctuary","Sualkuchi Silk Village","Navagraha Temple","Chandubi Lake"],
  "Kaziranga":["Kaziranga National Park","Rhino Safari Kohora","Elephant Safari","Bagori Range","Burapahar Range"],
  "Majuli":["Majuli Island","Kamalabari Satra","Auniati Satra","Garamur Satra","Dakhinpat Satra"],
  "Tezpur":["Agnigarh Hill","Cole Park","Nameri National Park","Bamuni Hills","Da Parbatia"],
  "Sivasagar":["Sivasagar Tank","Rang Ghar","Kareng Ghar","Shiva Dol","Joysagar Tank","Charaideo Maidams (Ahom Pyramids)"],
  "Haflong":["Jatinga Valley","Haflong Lake","Panimur Waterfall","Barail Wildlife Sanctuary"],
  "Manas":["Manas National Park","Beki River","Mathanguri"],
 }},
 "Bihar":{"cities":{
  "Patna":["Golghar","Patna Museum","Harmandir Sahib Patna Sahib","Kumhrar","Agam Kuan","Gandhi Maidan"],
  "Bodh Gaya":["Mahabodhi Temple","Bodhi Tree","Great Buddha Statue 80ft","Thai Monastery","Japanese Temple","Niranjana River Ghat","Dungeshwari Cave Temples"],
  "Nalanda":["Nalanda University Ruins","Nalanda Museum","Xuanzang Memorial Hall"],
  "Rajgir":["Gridhrakuta Hill","Vishwa Shanti Stupa","Saptaparni Cave","Venu Vana","Ropeway","Hot Springs"],
  "Vaishali":["Ashoka Pillar","Relic Stupa","Coronation Tank","Raja Vishal ka Garh"],
  "Gaya":["Vishnupad Temple","Falgu River","Brahmayoni Hill","Dungeshwari Hills"],
  "Sasaram":["Sher Shah Suri Tomb","Rohtasgarh Fort"],
 }},
 "Chhattisgarh":{"cities":{
  "Jagdalpur":["Chitrakote Falls (India's Niagara)","Tirathgarh Falls","Kanger Valley NP","Danteshwari Temple","Bastar Palace","Kotumsar Cave","Kailash Cave"],
  "Raipur":["Purkhouti Muktangan","Mahant Ghasi Das Museum","Dudhadhari Math"],
  "Amarkantak":["Narmada Udgam Kund","Kapildhara Falls","Kabir Chabutra","Sonemuda Falls"],
  "Bhoramdeo":["Bhoramdeo Temple (Chhattisgarh Khajuraho)","Madwa Mahal"],
  "Sirpur":["Sirpur Heritage Complex","Laxman Temple","Buddhist Vihara"],
 }},
 "Delhi":{"cities":{
  "Old Delhi":["Red Fort","Chandni Chowk","Jama Masjid","Fatehpuri Masjid","Khari Baoli Spice Market","Paranthe Wali Gali","Kinari Bazaar","Sheesha Ganj Gurudwara","Sisgang Gurudwara"],
  "New Delhi":["India Gate","Rashtrapati Bhavan","Lodhi Garden","Humayun's Tomb","Qutub Minar","National Museum","Safdarjung Tomb","Connaught Place","Janpath Market"],
  "South Delhi":["Hauz Khas Village & Fort","Dilli Haat","Lotus Temple","Akshardham Temple","Tughlaqabad Fort","Mehrauli Archaeological Park"],
  "Lutyens Delhi":["Parliament House","Rajpath Kartavya Path","Jantar Mantar","Bangla Sahib Gurudwara","Birla Mandir","Rashtrapati Bhavan Museum"],
  "East Delhi":["ISKCON Temple Delhi","Yamuna Ghat","Swaminarayan Akshardham"],
 }},
 "Goa":{"cities":{
  "Panaji":["Fontainhas Latin Quarter","Miramar Beach","Goa State Museum","Church of Our Lady of Immaculate Conception","Dona Paula","Reis Magos Fort"],
  "North Goa":["Baga Beach","Calangute Beach","Anjuna Flea Market","Vagator Beach","Chapora Fort","Aguada Fort","Sinquerim Beach","Morjim Beach (turtles)","Arambol Beach","Ashwem Beach"],
  "South Goa":["Palolem Beach","Colva Beach","Cabo de Rama Fort","Cotigao Wildlife Sanctuary","Butterfly Beach","Benaulim Beach","Agonda Beach"],
  "Old Goa":["Basilica of Bom Jesus (UNESCO)","Se Cathedral","Church of St Francis of Assisi","Archaeological Museum","Chapel of St Catherine"],
  "Dudhsagar":["Dudhsagar Falls","Spice Plantation","Mollem National Park"],
 }},
 "Gujarat":{"cities":{
  "Ahmedabad":["Sabarmati Ashram","Adalaj Stepwell","Sidi Saiyyed Mosque (Jali)","Calico Museum of Textiles","Kankaria Lake","Bhadra Fort","Hutheesing Jain Temple","Manek Chowk Night Market","Teen Darwaza","Swaminarayan Temple Kalupur"],
  "Rann of Kutch":["White Rann (Great Rann)","Rann Utsav","Kalo Dungar Black Hill","Dhordo Village","Flamingo City","Dholavira Indus Valley (UNESCO)","Mandvi Beach","Hodka Village"],
  "Dwarka":["Dwarkadhish Temple","Bet Dwarka Island","Nageshwar Jyotirlinga","Gomti Ghat","Rukmini Devi Temple","Shivrajpur Beach"],
  "Statue of Unity":["Statue of Unity (World's tallest)","Valley of Flowers Kevadia","Jungle Safari","Sardar Sarovar Dam","Cactus Garden","Tent City Narmada"],
  "Somnath":["Somnath Jyotirlinga","Triveni Sangam","Bhalka Tirth (Krishna last moments)","Somnath Museum"],
  "Gir Forest":["Gir National Park (Asiatic Lions)","Sasan Gir","Devaliya Safari Park","Tulshishyam Hot Springs"],
  "Palitana":["Palitana Jain Temples (900 temples)","Shatrunjaya Hill","Adinath Temple"],
  "Vadodara":["Laxmi Vilas Palace","Champaner-Pavagadh (UNESCO)","Sayaji Baug","Maharaja Fateh Singh Museum"],
  "Ambaji":["Ambaji Temple (Shakti Peetha)","Gabbar Hill","Kumbharia Jain Temples"],
  "Patan":["Rani ki Vav (UNESCO)","Sahastralinga Talav","Patola Heritage"],
  "Lothal":["Lothal Indus Valley Site","Dockyard Ruins","Lothal Museum"],
  "Nathdwara":["Shrinathji Temple","Nathdwara Pichwai Art","Eklingji Temple"],
  "Saputara":["Saputara Hill Station","Gira Waterfalls","Sunset Point","Vansda National Park"],
 }},
 "Haryana":{"cities":{
  "Kurukshetra":["Brahma Sarovar","Jyotisar (Bhagavad Gita birthplace)","Sthaneshwar Mahadev","Kurukshetra Panorama","Sannihit Sarovar","Bhadrakali Temple"],
  "Panchkula":["Pinjore Gardens","Morni Hills","Bhima Devi Temple Museum"],
  "Panipat":["Panipat Museum","Kala Amb","Ibrahim Lodi Tomb","Panipat Battlefield"],
  "Faridabad":["Surajkund","Badkhal Lake","Aravalli Biodiversity Park"],
  "Gurugram":["Kingdom of Dreams","Sultanpur National Park","Damdama Lake"],
  "Alwar":["Alwar City Palace","Siliserh Lake Palace","Sariska Tiger Reserve","Bhangarh Fort"],
 }},
 "Himachal Pradesh":{"cities":{
  "Manali":["Rohtang Pass","Solang Valley","Hidimba Devi Temple","Old Manali Village","Vashisht Hot Springs","Beas River Rafting","Jogini Falls","Hampta Pass Trek","Naggar Castle","Jana Falls"],
  "Shimla":["The Ridge & Mall Road","Christ Church","Jakhu Temple Ropeway","Kufri","Chail","Chadwick Falls","State Museum","Annandale","Mashobra","Naldehra Golf Course"],
  "Dharamshala":["Tsuglagkhang Complex (Dalai Lama Temple)","Bhagsu Waterfall","Triund Trek","Namgyal Monastery","Tibet Museum","Dharamshala Cricket Stadium"],
  "McLeod Ganj":["Bhagsu Nag Temple","Dharamkot Village","Library of Tibetan Works","Bhagsunag Cafe Strip"],
  "Kasol":["Kasol Village","Kheerganga Trek & Hot Springs","Malana Village","Tosh Village","Rasol Village","Grahan Village","Pulga","Pin Parvati Pass"],
  "Spiti Valley":["Key Monastery","Kaza Town","Chandratal Lake","Pin Valley National Park","Hikkim Post Office (world's highest)","Komik Village","Langza Buddha","Kibber","Tabo Monastery","Dhankar Monastery & Lake","Nako Lake"],
  "Kinnaur":["Sangla Valley","Chitkul (last Indian village)","Kalpa","Nako Lake","Recong Peo","Kamru Fort","Baspa River"],
  "Dalhousie":["Khajjiar (mini Switzerland)","Dainkund Peak","Chamera Lake","Panchpula","St Francis Church"],
  "Bir Billing":["Bir Paragliding (world's 2nd best)","Billing Launch Site","Tibetan Colony","Chokling Monastery","Tea Garden"],
  "Mandi":["Mandi Town (Chhoti Kashi)","Rewalsar Lake","Prashar Lake Trek","Pandoh Dam","Shikari Devi Temple"],
  "Chamba":["Manimahesh Lake Trek","Khajjiar","Chaugan Ground","Laxmi Narayan Temple"],
  "Palampur":["Palampur Tea Gardens","Baijnath Temple","Kangra Valley Railway"],
  "Kullu":["Kullu Valley","Bijli Mahadev Temple","Great Himalayan NP","Raghunath Temple","Dussehra Festival Ground"],
 }},
 "Jharkhand":{"cities":{
  "Ranchi":["Hundru Falls","Jonha Falls","Rock Garden","Dassam Falls","Pahari Mandir","Tagore Hill"],
  "Jamshedpur":["Jubilee Park","Dalma Wildlife Sanctuary","Dimna Lake"],
  "Deoghar":["Baidyanath Dham Jyotirlinga","Tapovan Cave","Nandan Pahar","Trikut Ropeway"],
  "Netarhat":["Netarhat Sunrise Point","Upper Ghagri Falls","Lower Ghagri Falls","Magnolia Point"],
 }},
 "Karnataka":{"cities":{
  "Hampi":["Virupaksha Temple","Vittala Temple & Stone Chariot","Matanga Hill Sunrise","Lotus Mahal","Elephant Stables","Tungabhadra Coracle","Hemakuta Hill Temples","Achyutaraya Temple","Ugra Narasimha Monolith","Hazara Rama Temple"],
  "Bengaluru":["Cubbon Park","Lalbagh Botanical Garden","ISKCON Temple","Tipu Sultan Palace","Vidhana Soudha","HAL Aerospace Museum","Ulsoor Lake","Nandi Hills (60km)"],
  "Mysuru":["Mysore Palace (Amba Vilas)","Chamundi Hills & Bull","Brindavan Gardens","Mysore Zoo","Karanji Lake","St Philomena's Cathedral","Devaraja Market","Srirangapatna Fort"],
  "Coorg":["Abbey Falls","Raja's Seat Madikeri","Dubare Elephant Camp","Talacauvery","Nagarhole National Park","Iruppu Falls","Mandalpatti Viewpoint"],
  "Chikmagalur":["Mullayanagiri Peak","Baba Budangiri","Kudremukh National Park","Hebbe Falls","Coffee Estate Tours","Kemmanagundi","Z Point"],
  "Gokarna":["Om Beach","Mahabaleshwar Temple Gokarna","Half Moon Beach","Paradise Beach","Kudle Beach","Mirjan Fort"],
  "Badami":["Badami Cave Temples","Pattadakal (UNESCO)","Aihole (Temple Town)","Bhutanatha Temple","Agastya Lake"],
  "Belur & Halebidu":["Chennakeshava Temple Belur","Hoysaleswara Temple Halebidu","Kedareshwara Temple"],
  "Kabini":["Kabini Backwaters","Nagarhole Tiger Reserve Safari","Boat Safari"],
  "Shravanabelagola":["Gommateshwara Statue Bahubali","Chandragiri Hill","Vindhyagiri Hill"],
  "Udupi":["Krishna Temple Udupi","Malpe Beach","St Mary's Island","Kaup Beach Lighthouse"],
  "Sakleshpur":["Manjarabad Fort","Bisle Ghat Viewpoint","Magajahalli Falls"],
  "Dandeli":["Dandeli Wildlife Sanctuary","Syntheri Rocks","Kali River Rafting","Kavala Caves"],
 }},
 "Kerala":{"cities":{
  "Munnar":["Eravikulam NP (Nilgiri Tahr)","Mattupetty Dam","Echo Point","Tea Garden Visits","Anamudi Peak","Top Station","Attukad Waterfalls","Kundala Lake","Rajamala"],
  "Alleppey":["Alleppey Backwaters Houseboat","Vembanad Lake","Alappuzha Beach","Marari Beach","Ambalapuzha Krishna Temple","Pathiramanal Island"],
  "Kovalam":["Lighthouse Beach","Hawah Beach","Samudra Beach","Vizhinjam Mosque"],
  "Wayanad":["Edakkal Caves","Chembra Peak Trek","Pookode Lake","Banasura Sagar Dam","Muthanga Wildlife Sanctuary","Soochipara Falls","Meenmutty Falls","Neelimala Viewpoint"],
  "Thekkady":["Periyar Tiger Reserve Boat Ride","Spice Plantation Tour","Bamboo Rafting","Vandanmedu Cardamom"],
  "Kochi":["Fort Kochi Chinese Fishing Nets","Mattancherry Palace","Paradesi Jewish Synagogue","Marine Drive","St Francis Church","Santa Cruz Basilica","Kerala Folklore Museum","Princess Street"],
  "Varkala":["Varkala Cliff (Papanasam Beach)","Janardanaswamy Temple","Sivagiri Mutt","North Cliff"],
  "Thrissur":["Vadakkunnathan Temple","Thrissur Pooram","Athirapally Falls","Vazhachal Falls","Guruvayur Temple"],
  "Guruvayur":["Guruvayur Temple","Punnathur Kotta Elephant Sanctuary"],
  "Palakkad":["Palakkad Fort","Silent Valley National Park","Dhoni Waterfalls","Malampuzha Dam","Nelliyampathy Hills"],
  "Kasaragod":["Bekal Fort","Bekal Beach","Chandragiri Fort"],
  "Munroe Island":["Munroe Island Kayaking","Ashtamudi Lake Canoe"],
 }},
 "Madhya Pradesh":{"cities":{
  "Khajuraho":["Lakshmana Temple","Kandariya Mahadev Temple","Chitragupta Temple","Devi Jagadamba Temple","Jain Temples","Archaeological Museum","Raneh Falls","Panna National Park"],
  "Ujjain":["Mahakaleshwar Jyotirlinga","Kal Bhairav Temple","Shipra River Ghats","Harsiddhi Temple","Sandipani Ashram","Ram Ghat","Mangalnath Temple","Vikram Kirti Mandir","Gadkalika Temple"],
  "Gwalior":["Gwalior Fort","Man Singh Palace","Teli ka Mandir","Jai Vilas Palace Museum","Tansen Tomb","Sas-Bahu Temple","Gujari Mahal Museum"],
  "Indore":["Rajwada Palace","Lal Bagh Palace","Sarafa Bazaar Night Food Street","Kanch Mandir Glass Temple","Chappan Dukan","Patalpani Waterfall","Tincha Falls"],
  "Bhopal":["Taj ul Masajid (largest mosque in India)","Bharat Bhavan","Van Vihar NP","Upper Lake","Gohar Mahal","Bhimbetka Rock Shelters (UNESCO)","Sanchi (46km)"],
  "Pachmarhi":["Dhupgarh Sunrise (MP's highest)","Pandav Caves","Bee Falls","Jata Shankar Cave","Priyadarshini Point","Handi Khoh","Rajat Prapat","Apsara Vihar","Chauragarh Temple Trek"],
  "Orchha":["Orchha Fort","Ram Raja Temple (Ram as King)","Jahangir Mahal","Chattris Betwa Ghats","Laxminarayan Temple"],
  "Sanchi":["Sanchi Stupa (UNESCO)","Ashoka Pillar","Buddhist Monastery Ruins","Udaygiri Caves"],
  "Omkareshwar":["Omkareshwar Jyotirlinga","Mamleshwar Temple","Parikrama Island Walk","Narmada Ghat"],
  "Amarkantak":["Narmada Udgam Kund","Kapildhara Falls","Kabir Chabutra","Sonemuda Falls","Sone Nadi Udgam"],
  "Mandu":["Jahaz Mahal","Hindola Mahal","Rani Roopmati Pavilion","Baz Bahadur Palace","Jama Masjid Mandu","Echo Point"],
  "Maheshwar":["Maheshwar Fort & Ghats","Ahilya Bai Holkar Temple","Maheshwari Saree Weavers","Narmada Ghat"],
  "Chitrakoot":["Ramghat","Kamadgiri Parikarma","Bharat Milap Temple","Gupt Godavari","Hanuman Dhara","Sati Anusuiya Ashram","Sphatik Shila"],
  "Datia":["Pitambara Peeth (Datia Devi)","Datia Palace","Sonagiri Jain Temples"],
  "Maihar":["Maa Sharda Temple (Maihar Devi)","Trikuta Hill","Alha Udal Akhada"],
  "Panna":["Panna National Park","Pandav Falls","Ken River","Panna Diamond Mines"],
 }},
 "Maharashtra":{"cities":{
  "Mumbai":["Marine Drive","Gateway of India","Elephanta Caves (UNESCO)","CST Station (UNESCO)","Dharavi","Juhu Beach","Bandstand Promenade","Sanjay Gandhi National Park","Siddhivinayak Temple","Haji Ali Dargah","Mahalaxmi Temple","Mount Mary Church Bandra","Kala Ghoda","Colaba Causeway","Worli Sea Face","Girgaon Chowpatty","Film City Goregaon"],
  "Pune":["Shaniwarwada","Aga Khan Palace","Sinhagad Fort","Parvati Hill & Temple","Osho International Meditation Resort","Dagdusheth Halwai Ganpati","Lal Mahal","Vishrambaug Wada","Rajiv Gandhi Zoo","Tribal Cultural Museum"],
  "Shirdi":["Sai Baba Samadhi Mandir","Dwarkamai Masjid","Chavadi (Sai Baba's resting place)","Gurusthan","Lendi Baug","Khandoba Temple"],
  "Nashik":["Trimbakeshwar Temple (Jyotirlinga)","Sula Vineyards","Pandu Lena Caves","Pandavleni Caves","Kalaram Temple","Muktidham Temple","Saptashrungi Temple"],
  "Shani Shingnapur":["Shani Shingnapur Temple (no doors village)","Achala Shanishwar"],
  "Bhimashankar":["Bhimashankar Jyotirlinga","Bhimashankar Wildlife Sanctuary","Nagphani Duke's Nose","Shidi Ghat Trek"],
  "Aurangabad":["Ajanta Caves (UNESCO)","Ellora Caves (UNESCO)","Bibi Ka Maqbara (Mini Taj)","Daulatabad Fort","Panchakki Water Mill","Grishneshwar Jyotirlinga"],
  "Mahabaleshwar":["Venna Lake","Pratapgad Fort","Mapro Garden","Wilson Point (highest)","Elephant Head Point","Kate's Point","Lingmala Waterfall","Strawberry Farms"],
  "Panchgani":["Table Land Panchgani","Sydney Point","Devil's Kitchen","Rajpuri Caves","Strawberry Valley"],
  "Lonavala":["Bhushi Dam","Karla Caves","Bhaja Caves","Tiger's Leap","Rajmachi Fort","Lohagad Fort","Visapur Fort"],
  "Pandharpur":["Vitthal Rukmini Temple","Chandrabhaga River Ghat","Pundalik Temple","Wari Pilgrimage"],
  "Alandi":["Sant Dnyaneshwar Samadhi Mandir","Indrayani River Ghat","Siddheshwar Temple"],
  "Kolhapur":["Mahalaxmi Temple Kolhapur","New Palace Museum","Rankala Lake","Panhala Fort","Jotiba Temple","Dajipur Wildlife Sanctuary"],
  "Sindhudurg":["Sindhudurg Fort (sea fort)","Tarkarli Beach","Malvan Beach","Scuba Diving Tarkarli","Devbag Sangam Beach"],
  "Ganpatipule":["Swayambhu Ganpati Temple","Ganpatipule Beach","Jaigad Fort"],
  "Tuljapur":["Tuljabhavani Devi Temple (Maratha Kuldevi)","Gomukhi Tirtha"],
  "Akkalkot":["Swami Samarth Math","Akkalkot Niwasini Temple"],
  "Raigad":["Raigad Fort (Shivaji's Capital)","Pachad Village","Torna Fort (Shivaji's first)","Lingana Fort"],
  "Murud":["Murud-Janjira Sea Fort","Murud Beach","Kashid Beach"],
  "Trimbakeshwar":["Trimbakeshwar Jyotirlinga","Brahmagiri Hill Trek","Godavari Udgam","Kushavarta Kund"],
  "Tadoba":["Tadoba Andhari Tiger Reserve","Tiger Safari","Tadoba Lake","Moharli Range"],
  "Matheran":["Panorama Point","Charlotte Lake","One Tree Hill","Echo Point","No-vehicle Hill Station"],
  "Nagpur":["Deekshabhoomi (Ambedkar Memorial)","Dragon Palace Temple","Futala Lake","Ramtek Fort Temple","Ambazari Lake"],
  "Wai":["Dholya Ganpati Temple","Menawali Ghats","Krishna River Ghats","Pandavgad Fort"],
  "Jejuri":["Khandoba Temple (Sonyachi Jejuri)"],
  "Dehu":["Sant Tukaram Maharaj Temple","Dehu Village"],
 }},
 "Manipur":{"cities":{
  "Imphal":["Loktak Lake (floating phumdis)","Ima Keithel (Mother's Market)","Kangla Fort","Govindajee Temple","Keibul Lamjao NP (floating)","Imphal War Cemetery"],
  "Moreh":["Indo-Myanmar Border Town","Moreh Market"],
  "Ukhrul":["Shirui Lily Peak","Khangkhui Cave","Sihai Village"],
 }},
 "Meghalaya":{"cities":{
  "Shillong":["Umiam Lake (Barapani)","Ward's Lake","Don Bosco Museum","Elephant Falls","Shillong Peak","Mawphlang Sacred Grove","Cathedral of Mary Help of Christians"],
  "Cherrapunjee":["Nohkalikai Falls (India's tallest plunge)","Double Decker Living Root Bridge","Mawsmai Cave","Seven Sisters Falls","Dainthlen Falls","Wei Sawdong Falls","Kynrem Falls"],
  "Mawlynnong":["Mawlynnong (Asia's cleanest village)","Living Root Bridge","Sky Walk Bamboo","Bangladesh Border View"],
  "Dawki":["Dawki Umngot River (crystal clear)","Shnongpdeng Camping","Bangladesh Border","Boat Rides"],
  "Nongriat":["Nongriat Root Bridge Trek","Rainbow Falls","Double Root Bridge","Tyrna Village"],
  "Tura":["Nokrek National Park (Red Panda)","Balpakram NP","Tura Peak"],
 }},
 "Mizoram":{"cities":{
  "Aizawl":["Mizoram State Museum","Durtlang Hills","Solomon's Temple (largest in Asia)","Tamdil Lake","Reiek Heritage Village"],
  "Phawngpui":["Phawngpui Blue Mountain (highest)","Phawngpui NP"],
  "Champhai":["Champhai Valley","Myanmar Border View","Murlen NP"],
 }},
 "Nagaland":{"cities":{
  "Kohima":["Kohima War Cemetery","Dzukou Valley Trek","Hornbill Festival Ground (Dec 1-10)","Kisama Heritage Village","Nagaland State Museum","Japfu Peak","Khonoma Green Village"],
  "Mokokchung":["Longkhum Village","Ungma Village (largest Naga village)"],
  "Mon":["Konyak Tribe Villages","Longwa Village (India-Myanmar split)","Angh's Palace"],
  "Dzukou":["Dzukou Valley Trek","Japfu Peak","Seasonal Wildflower Meadows"],
 }},
 "Odisha":{"cities":{
  "Puri":["Jagannath Temple","Rath Yatra Ground","Puri Beach","Swargadwar Ghat","Gundicha Temple","Narendra Tank","Golden Beach"],
  "Konark":["Konark Sun Temple (UNESCO)","Chandrabhaga Beach","Konark Dance Festival Ground","Ramachandi Temple"],
  "Bhubaneswar":["Lingaraja Temple","Udayagiri & Khandagiri Caves","Nandankanan Zoo","Mukteshwar Temple","Rajarani Temple","Brahmeshwar Temple","Dhauli Peace Pagoda"],
  "Chilika Lake":["Satpada (Irrawaddy Dolphins)","Nalabana Bird Island","Kalijai Temple Island","Mangalajodi Bird Sanctuary"],
  "Daringbadi":["Daringbadi Hill Station (Kashmir of Odisha)","Coffee Plantation","Pine Forest","Pudumjore Falls"],
  "Simlipal":["Simlipal Tiger Reserve","Barehipani Falls (India's 2nd highest)","Joranda Falls"],
  "Bhitarkanika":["Bhitarkanika Wildlife Sanctuary","Mangrove Forest","Olive Ridley Turtles","Gahirmatha Beach"],
 }},
 "Punjab":{"cities":{
  "Amritsar":["Harmandir Sahib (Golden Temple)","Jallianwala Bagh","Wagah Border Ceremony","Durgiana Temple","Gobindgarh Fort","Partition Museum","Hall Bazaar","Maharaja Ranjit Singh Panorama"],
  "Chandigarh":["Rock Garden (Nek Chand)","Sukhna Lake","Rose Garden","Capitol Complex (UNESCO Le Corbusier)","Government Museum","Leisure Valley","Sector 17 Plaza"],
  "Patiala":["Qila Mubarak","Sheesh Mahal","Bahadurgarh Fort","Kali Mata Temple","Moti Bagh Palace"],
  "Anandpur Sahib":["Takht Sri Keshgarh Sahib","Virasat-e-Khalsa Museum","Naina Devi Temple","Fatehgarh Sahib"],
  "Ludhiana":["Ranjit Singh War Museum","Punjab Agricultural University Museum","Lodhi Fort"],
 }},
 "Rajasthan":{"cities":{
  "Jaipur":["Hawa Mahal","City Palace","Amber Fort (Amer)","Nahargarh Fort","Jaigarh Fort","Jantar Mantar (UNESCO)","Albert Hall Museum","Jal Mahal","Galtaji Monkey Temple","Birla Mandir","Chokhi Dhani"],
  "Udaipur":["City Palace","Lake Pichola Boat Ride","Jag Mandir Palace","Sajjangarh Monsoon Palace","Bagore Ki Haveli","Saheliyon ki Bari","Fateh Sagar Lake","Vintage Car Museum","Eklingji Temple (22km)","Haldighati (40km)"],
  "Jodhpur":["Mehrangarh Fort","Jaswant Thada","Umaid Bhawan Palace","Ghanta Ghar Clock Tower","Mandore Gardens","Bishnoi Village Safari","Rao Jodha Desert Rock Park","Kaylana Lake"],
  "Jaisalmer":["Jaisalmer Fort (Golden Fort)","Patwon Ki Haveli","Sam Sand Dunes","Kuldhara Abandoned Village","Gadisar Lake","Khuri Dunes","Bada Bagh Cenotaphs","Tanot Mata Temple","Longewala War Memorial","Desert National Park"],
  "Pushkar":["Brahma Temple (only one in world)","Pushkar Lake Ghats","Savitri Temple Ropeway","Camel Fair Ground","Pushkar Bazaar"],
  "Ajmer":["Dargah Ajmer Sharif","Adhai Din Ka Jhonpra","Ana Sagar Lake","Taragarh Fort","Nasiyan Jain Temple"],
  "Bikaner":["Junagarh Fort","Karni Mata Temple (Rat Temple)","Lalgarh Palace","National Camel Research Centre","Gajner Wildlife Sanctuary"],
  "Chittorgarh":["Chittorgarh Fort (largest in India)","Vijay Stambha","Rani Padmini Palace","Kirti Stambha","Meera Temple"],
  "Mount Abu":["Dilwara Jain Temples (marble masterpiece)","Nakki Lake","Guru Shikar Peak","Achalgarh Fort","Wildlife Sanctuary"],
  "Ranthambore":["Ranthambore Tiger Reserve","Ranthambore Fort (UNESCO)","Padam Talao","Rajbag Lake","Zone 1-10 Safaris"],
  "Bundi":["Bundi Palace","Taragarh Fort","Raniji ki Baori Stepwell","Nawal Sagar Lake","Sukh Mahal"],
  "Nathdwara":["Shrinathji Temple (Vallabh Sampraday)","Nathdwara Pichwai Art","Rajsamand Lake"],
  "Ranakpur":["Ranakpur Jain Temple (1444 pillars)","Muchhal Mahavir Temple","Kumbhalgarh Fort"],
  "Kota":["Kota Garh Palace","Chambal Gardens","Kishore Sagar Lake","Garadia Mahadev Temple"],
  "Alwar":["Alwar City Palace","Siliserh Lake Palace","Sariska Tiger Reserve","Bhangarh Fort (haunted)","Neemrana Fort Palace"],
  "Jalore":["Sunder Mata Temple","Jalore Fort","Topeswara Mahadev"],
 }},
 "Sikkim":{"cities":{
  "Gangtok":["Rumtek Monastery","Tsomgo Lake (Changu)","Nathu La Pass","MG Marg","Do Drul Chorten","Enchey Monastery","Hanuman Tok","Tashi Viewpoint","Flower Exhibition Centre"],
  "Pelling":["Pemayangtse Monastery","Rabdentse Ruins","Kanchenjunga View","Skywalk Pelling","Singshore Bridge","Khecheopalri Lake","Rimbi Waterfalls"],
  "Lachung":["Yumthang Valley (Valley of Flowers)","Zero Point (18000ft)","Shingba Rhododendron Sanctuary","Lachung Monastery"],
  "Yuksom":["Norbugang Coronation Throne","Dubdi Monastery (oldest)","Kanchenjunga Base Camp Trek","Tashiding Monastery"],
  "Ravangla":["Tathagata Tsal Buddha Park","Maenam Wildlife Sanctuary","Ralong Monastery","Borong Hot Springs"],
  "Namchi":["Chardham Replica","Samdruptse Hill (Guru Padmasambhava statue)","Rock Garden"],
 }},
 "Tamil Nadu":{"cities":{
  "Madurai":["Meenakshi Amman Temple","Thirumalai Nayak Mahal","Gandhi Memorial Museum","Alagar Koil","Koodal Azhagar Temple","Thiruparankundram Murugan Temple"],
  "Chennai":["Marina Beach (world's 2nd longest)","Kapaleeshwarar Temple","Fort St George","Santhome Basilica","Government Museum","Elliot's Beach Besant Nagar","Valluvar Kottam"],
  "Mahabalipuram":["Shore Temple (UNESCO)","Five Rathas","Arjuna's Penance","Mahishasura Mardini Cave","Tiger Cave","Krishna's Butter Ball"],
  "Ooty":["Nilgiri Mountain Railway (UNESCO)","Government Botanical Garden","Ooty Lake","Doddabetta Peak","Pykara Lake & Falls","Rose Garden","Sim's Park Coonoor","Dolphin's Nose Coonoor"],
  "Kodaikanal":["Kodaikanal Lake","Coaker's Walk","Silver Cascade Falls","Pillar Rocks","Berijam Lake","Bryant Park","Green Valley View"],
  "Kanyakumari":["Vivekananda Rock Memorial","Thiruvalluvar Statue","Sunrise/Sunset Confluence","Kumari Amman Temple","Gandhi Memorial","Padmanabhapuram Palace (nearby)"],
  "Rameswaram":["Ramanathaswamy Temple (22 corridors)","Pamban Bridge","Dhanushkodi Ghost Town","Agni Theertham","Adam's Bridge View"],
  "Thanjavur":["Brihadeeswara Big Temple (UNESCO)","Thanjavur Palace","Saraswathi Mahal Library"],
  "Pondicherry":["French Quarter White Town","Auroville Matrimandir","Sri Aurobindo Ashram","Promenade Beach","Serenity Beach","Paradise Beach","Arikamedu Roman Site"],
  "Tiruchirappalli":["Srirangam Ranganathaswamy Temple (largest functioning)","Rock Fort Temple","Jambukeswarar Temple"],
  "Chidambaram":["Chidambaram Nataraja Temple (Akash Lingam)","Pichavaram Mangrove Forest"],
  "Mudumalai":["Mudumalai Tiger Reserve","Elephant Camp Theppakadu","Masinagudi"],
 }},
 "Telangana":{"cities":{
  "Hyderabad":["Charminar","Golconda Fort","Hussain Sagar Tank Bund","Salar Jung Museum","Qutb Shahi Tombs","Ramoji Film City","Lumbini Park","Birla Mandir","Chowmahalla Palace","Falaknuma Palace","Laad Bazaar","Mecca Masjid"],
  "Warangal":["Warangal Fort","Thousand Pillar Temple","Bhadrakali Temple","Pakhal Lake","Ramappa Temple (UNESCO)"],
  "Nagarjunasagar":["Nagarjunasagar Dam","Nagarjunakonda Museum Island"],
  "Medak":["Medak Church (largest diocese in Asia)","Medak Fort","Pocharam Wildlife Sanctuary"],
 }},
 "Tripura":{"cities":{
  "Agartala":["Ujjayanta Palace","Neermahal Water Palace","Tripura Sundari Temple","Sipahijola Wildlife Sanctuary","Fourteen Gods Temple"],
  "Udaipur (Tripura)":["Tripura Sundari Temple Matabari (Shakti Peetha)","Chabimura Rock Carvings"],
  "Unakoti":["Unakoti Rock Carvings (9th-11th century)","Unakoti Shiva Head","Forest Trail"],
 }},
 "Uttar Pradesh":{"cities":{
  "Varanasi":["Manikarnika Ghat","Dashashwamedh Ghat (Ganga Aarti)","Assi Ghat","Kashi Vishwanath Temple","Sarnath","BHU Museum","Ganga Boat Ride at Dawn","Tulsi Manas Mandir","Sankat Mochan Temple","Ramnagar Fort","New Vishwanath Temple BHU"],
  "Agra":["Taj Mahal (UNESCO)","Agra Fort (UNESCO)","Fatehpur Sikri (UNESCO)","Mehtab Bagh","Itmad-ud-Daulah Baby Taj","Akbar's Tomb Sikandra","Kinari Bazaar"],
  "Lucknow":["Bada Imambara & Bhul-Bhulaiya","Rumi Darwaza","Residency Ruins","Chota Imambara","Hazratganj Market","Dilkusha Palace","Dr Ambedkar Memorial","Begum Hazrat Mahal Park"],
  "Ayodhya":["Ram Janmabhoomi Ram Mandir","Hanuman Garhi","Kanak Bhavan","Ram ki Paidi Ghats","Sita Ki Rasoi","Dashrath Mahal","Mani Parvat","Guptar Ghat","Nageshwarnath Temple"],
  "Mathura":["Krishna Janmabhoomi Temple","Dwarkadheesh Temple","Vishram Ghat","Mathura Museum","Radha Kund","Potara Kund"],
  "Vrindavan":["Banke Bihari Temple","Prem Mandir (marble)","ISKCON Vrindavan","Radha Raman Temple","Seva Kunj & Nidhuvan","Rangji Temple","Govind Dev Temple","Vrindavan Parikrama"],
  "Prayagraj":["Triveni Sangam","Anand Bhavan","Allahabad Fort","Khusro Bagh","Alopi Devi Temple","Kumbh Mela Ground","Bharadwaj Ashram"],
  "Jhansi":["Jhansi Fort","Rani Mahal Museum","Lakshmibai Memorial"],
  "Chitrakoot":["Ramghat","Kamadgiri Parikarma","Bharat Milap Temple","Gupt Godavari","Hanuman Dhara","Sphatik Shila"],
  "Gorakhpur":["Gorakhnath Temple","Ramgarh Tal Lake","Geeta Press Gorakhpur"],
  "Barsana":["Radha Rani Temple","Lathmar Holi Ground","Rangili Mahal"],
  "Nandgaon":["Nandgaon Temple (Nand Baba)","Lathmar Holi Nandgaon"],
  "Naimisharanya":["Chakra Tirtha","Vyasa Gaddi","Lalita Devi Temple","96 Kosi Parikrama"],
  "Vindhyachal":["Vindhyavasini Devi Temple (Shakti Peetha)","Ashtabhuja Temple","Kali Khoh Temple"],
  "Kushinagar":["Mahaparinirvana Temple (reclining Buddha)","Ramabhar Stupa","Chinese Temple"],
  "Sravasti":["Jetavana Monastery","Anandabodhi Tree","Saheth-Maheth Site","Angulimala Stupa"],
  "Govardhan":["Govardhan Hill","Mukharvind Temple","Surabhi Kund","Mansi Ganga","84 Kos Parikrama"],
 }},
 "Uttarakhand":{"cities":{
  "Rishikesh":["Beatles Ashram Chaurasi Kutia","Lakshman Jhula","Ram Jhula","Triveni Ghat Aarti","Neelkanth Mahadev","Bungee Jumping (India's highest)","White Water Rafting","Parmarth Niketan","Sivananda Ashram","Rajaji National Park"],
  "Haridwar":["Har Ki Pauri Ganga Aarti","Chandi Devi Temple Ropeway","Mansa Devi Temple Ropeway","Maya Devi Temple","Patanjali Yogpeeth","Saptrishi Ashram","Shantikunj"],
  "Nainital":["Naini Lake Boating","Tiffin Top Dorothy's Seat","Snow View Ropeway","Naina Devi Temple","Bhimtal Lake","Sattal Lakes","Mukteshwar Viewpoint","Kilbury Bird Sanctuary"],
  "Mussoorie":["Gun Hill Ropeway","Kempty Falls","Lal Tibba Highest Point","Char Dukan Landour","Camel's Back Road","Company Garden","Cloud End","Jwala Devi Temple"],
  "Kedarnath":["Kedarnath Temple (Jyotirlinga)","Vasuki Tal Trek","Bhairav Temple","Chorabari Glacier","Gaurikund","Triyuginarayan Temple"],
  "Badrinath":["Badrinath Temple (Char Dham)","Mana Village (last Indian village)","Bhim Pul","Vasudhara Falls","Vyas Gufa","Ganesh Gufa","Neelkanth Peak View"],
  "Auli":["Auli Ski Resort","Nanda Devi View","Gorson Bugyal Trek","Asia's Longest Cable Car","Artificial Lake Auli"],
  "Jim Corbett":["Dhikala Zone Tiger Safari","Bijrani Zone","Sitabani Zone","Garjia Devi Temple","Corbett Museum Kaladhungi"],
  "Valley of Flowers":["Valley of Flowers NP (UNESCO)","Hemkund Sahib Gurudwara","Ghangaria Base Camp","Bhyundar Village"],
  "Lansdowne":["Bhim Pakora","Tip N Top Viewpoint","Tarkeshwar Mahadev","War Memorial Lansdowne"],
  "Chopta":["Tungnath Temple (highest Shiva temple)","Chandrashila Peak Trek","Deoria Tal","Ukhimath"],
  "Munsiyari":["Munsiyari (Little Kashmir)","Khaliya Top Trek","Nanda Devi View","Milam Glacier Trek","Birthi Falls"],
  "Gangotri":["Gangotri Temple","Gaumukh Glacier Trek","Tapovan Meadow","Bhairon Ghati"],
  "Yamunotri":["Yamunotri Temple (Char Dham)","Janki Chatti Base","Surya Kund Hot Spring","Saptarishi Kund Trek"],
  "Binsar":["Binsar Wildlife Sanctuary","Zero Point Viewpoint","Kasar Devi Temple"],
  "Chakrata":["Tiger Falls","Chilmiri Neck Viewpoint","Deoban Forest","Mundali Meadows"],
 }},
 "West Bengal":{"cities":{
  "Kolkata":["Howrah Bridge","Victoria Memorial","Dakshineswar Kali Temple","Belur Math","College Street Boi Para","Kumartuli Potter's Quarter","Park Street","Marble Palace","Mother Teresa Home","Kalighat Temple","Indian Museum","Rabindra Sarovar"],
  "Darjeeling":["Tiger Hill Sunrise (Kanchenjunga)","Batasia Loop","Tea Garden Tour Happy Valley","Darjeeling Himalayan Railway (UNESCO)","HMI & Zoo","Peace Pagoda","Ghoom Monastery","Observatory Hill","Padmaja Naidu Zoo"],
  "Sundarbans":["Sundarbans Tiger Reserve","Sajnekhali Watch Tower","Dobanki Watch Tower","Netidhopani Temple Ruins","Mangrove Forest Boat Tour","Gosaba Island"],
  "Bishnupur":["Bishnupur Terracotta Temples","Rasmancha","Madan Mohan Temple","Jorbangla Temple","Bankura Horse"],
  "Murshidabad":["Hazarduari Palace (1000 doors)","Katra Mosque","Imambara","Nashipur Palace","Kathgola Garden"],
  "Shantiniketan":["Vishwa Bharati University (Tagore's)","Rabindranath Tagore Ashram","Khoai Terrain","Sonajhuri Forest Saturday Haat"],
  "Kalimpong":["Deolo Hill Viewpoint","Durpin Monastery","Zong Dog Palri Fo-Brang Monastery","Flower Nurseries"],
 }},
 "Jammu & Kashmir":{"cities":{
  "Srinagar":["Dal Lake Shikara Ride","Nishat Bagh Mughal Garden","Shalimar Bagh","Shankaracharya Temple","Hazratbal Shrine","Chashme Shahi","Nagin Lake","Pari Mahal","Char Chinar Island","Hari Parbat Fort","Zero Bridge","Lal Chowk"],
  "Gulmarg":["Gulmarg Gondola (2nd highest in world)","Apharwat Peak Skiing","St Mary's Church","Alpather Lake","Khilanmarg Meadow","Gulmarg Biosphere Reserve"],
  "Pahalgam":["Betaab Valley","Aru Valley","Baisaran (mini Switzerland)","Lidder River Camp","Chandanwari","Sheshnag Lake Trek","Amarnath Cave Base"],
  "Sonamarg":["Thajiwas Glacier","Sindh River Camping","Zero Point","Vishansar Lake Trek","Krishnasar Lake","Gadsar Pass"],
  "Jammu":["Vaishno Devi Temple (Trikuta Hills)","Raghunath Temple","Dogra Art Museum","Bahu Fort","Amar Mahal Palace","Mubarak Mandi Heritage"],
  "Patnitop":["Patnitop Hill Station","Nathatop Skiing","Nag Temple","Sanasar Meadow"],
 }},
 "Ladakh":{"cities":{
  "Leh":["Leh Palace","Shanti Stupa","Leh Market (Tibetan)","Hemis Monastery (largest)","Thiksey Monastery","Spituk Monastery","Stok Palace Museum","Sankar Monastery","Hall of Fame Museum"],
  "Nubra Valley":["Diskit Monastery","Hunder Sand Dunes (Bactrian Camels)","Panamik Hot Springs","Turtuk Village (near Pakistan)","Sumur Monastery"],
  "Pangong Lake":["Pangong Tso Lake (3 Idiots)","Changthang Plateau","Spangmik Village","Merak Village","Lukung Camping"],
  "Magnetic Hill":["Magnetic Hill (anti-gravity)","Gurudwara Pathar Sahib","Hall of Fame","Zanskar-Indus Confluence (Sangam)","Phyang Monastery"],
  "Zanskar":["Chadar Trek (frozen Zanskar River)","Zangla Fort","Phugtal Monastery","Padum Village","Sani Monastery","Karsha Monastery"],
  "Tso Moriri":["Tso Moriri Lake","Korzok Monastery","Changpa Nomads","Norbu Sumdo"],
 }},
 "Andaman & Nicobar":{"cities":{
  "Port Blair":["Cellular Jail (Kala Pani)","Ross Island","Corbyn's Cove Beach","Samudrika Marine Museum","North Bay Island","Viper Island","Marina Park & Aquarium"],
  "Havelock Island":["Radhanagar Beach (Asia's best No 7)","Elephant Beach Snorkeling","Scuba Diving","Kalapathar Beach","Neil's Cove"],
  "Neil Island":["Natural Bridge Neil","Bharatpur Beach","Laxmanpur Beach","Sitapur Sunrise Beach"],
  "Baratang":["Limestone Caves","Mud Volcano","Parrot Island Roosting","Mangrove Creek Boat"],
  "Diglipur":["Ross & Smith Islands (walking sandbar)","Saddle Peak NP","Kalipur Beach (turtle nesting)"],
 }},
 "Chandigarh":{"cities":{
  "Chandigarh":["Rock Garden (Nek Chand's 40 acres)","Sukhna Lake","Rose Garden","Capitol Complex (UNESCO Le Corbusier)","Government Museum & Art Gallery","Leisure Valley","Sector 17 Plaza","Elante Mall"],
 }},
 "Lakshadweep":{"cities":{
  "Kavaratti":["Kavaratti Lagoon","Ujra Mosque","Marine Aquarium","Kavaratti Beach"],
  "Agatti":["Agatti Island Beach","Coral Reef Snorkeling","Lagoon Water Sports"],
  "Bangaram":["Bangaram Atoll","Uninhabited Island Stay","Scuba Diving","Shipwreck Dive Site"],
 }},
 "Puducherry":{"cities":{
  "Pondicherry":["French Quarter White Town","Auroville Matrimandir","Sri Aurobindo Ashram","Promenade Beach","Serenity Beach","Paradise Beach","Rock Beach","Ousteri Lake","Botanical Garden"],
  "Karaikal":["Karaikal Beach","Thirunallar Saneeswarar Temple"],
 }},
 "Dadra & Nagar Haveli":{"cities":{
  "Silvassa":["Vanganga Lake Garden","Tribal Cultural Museum","Satmaliya Deer Park","Dudhni Lake","Hirwa Van Garden"],
 }},
 "Daman & Diu":{"cities":{
  "Diu":["Diu Fort (Portuguese)","Nagoa Beach","INS Khukri Memorial","Gangeshwar Temple (sea rocks)","Naida Caves","Jallandhar Beach"],
  "Daman":["Daman Fort (Moti Daman)","Jampore Beach","Devka Beach","Bom Jesus Cathedral"],
 }},
}

CATEGORIES = [
  "Sunrise","Sunset","Golden Hour","Blue Hour / Night",
  "Historical","Mythological / Spiritual","Architectural",
  "Geographical / Landscape","Temple / Religious",
  "Food / Street Food","Cultural / Festival / Craft",
  "People / Portraits / Tribe","Adventure / Trek / Sports",
  "River / Waterfall / Lake / Sea","Forest / Wildlife / Safari",
  "Night Sky / Stars","Vlog / BTS / Travel Diary",
  "Drone Aerial","Timelapse / Hyperlapse",
  "Reels / Shorts","Interview / Conversation","Other",
]

# ═══════════════════════════════════════════════════════════════
#  DATABASE
# ═══════════════════════════════════════════════════════════════
def get_db():
    db = getattr(g,'_db',None)
    if db is None: db = g._db = sqlite3.connect(DB_PATH); db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_db(e=None):
    db = getattr(g,'_db',None)
    if db: db.close()

def init_db():
    with app.app_context():
        db = sqlite3.connect(DB_PATH)
        db.executescript("""
            CREATE TABLE IF NOT EXISTS visits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                state TEXT NOT NULL, city TEXT NOT NULL, place TEXT NOT NULL,
                visited INTEGER DEFAULT 0, vlogged INTEGER DEFAULT 0,
                uploaded INTEGER DEFAULT 0, notes TEXT DEFAULT '',
                visit_date TEXT DEFAULT '',
                created_at TEXT DEFAULT (datetime('now'))
            );
            CREATE UNIQUE INDEX IF NOT EXISTS idx_visits_loc ON visits(state,city,place);
            CREATE TABLE IF NOT EXISTS videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                state TEXT, city TEXT, place TEXT, category TEXT,
                filename TEXT, filepath TEXT, filesize TEXT,
                note TEXT DEFAULT '',
                uploaded_at TEXT DEFAULT (datetime('now'))
            );
        """)
        db.commit(); db.close()

# ═══════════════════════════════════════════════════════════════
#  HELPERS
# ═══════════════════════════════════════════════════════════════
def get_local_ip():
    try:
        s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.connect(('8.8.8.8',80))
        ip=s.getsockname()[0]; s.close(); return ip
    except: return '127.0.0.1'

def safe(s):
    s = ''.join('_' if c in '/\\:*?"<>|' or ord(c)<32 else c for c in str(s))
    s = s.strip(' .')[:120]
    return s if s not in ('', '.', '..') else 'Unknown'

def human_size(b):
    for u in ['B','KB','MB','GB']:
        if b<1024: return f"{b:.1f} {u}"
        b/=1024
    return f"{b:.2f} TB"

def unique_path(folder,filename):
    stem,suf=Path(filename).stem,Path(filename).suffix
    dest=folder/filename; n=1
    while dest.exists(): dest=folder/f"{stem}_{n}{suf}"; n+=1
    return dest

def auth_required(f):
    @wraps(f)
    def decorated(*args,**kwargs):
        if not session.get('authenticated'): return jsonify({'ok':False,'error':'Unauthorized'}),401
        if request.method != 'GET' and request.headers.get('Origin'):
            from urllib.parse import urlsplit
            if urlsplit(request.headers['Origin']).netloc != request.host:
                return jsonify({'ok':False,'error':'Invalid origin'}),403
        return f(*args,**kwargs)
    return decorated

# ═══════════════════════════════════════════════════════════════
#  ROUTES
# ═══════════════════════════════════════════════════════════════
@app.route('/')
def index():
    return render_template('index.html',
        local_ip=get_local_ip(), port=SERVER_PORT,
        india_data=json.dumps(INDIA_PLACES),
        categories=json.dumps(CATEGORIES),
        base_folder=BASE_FOLDER)

@app.route('/api/ping')
def ping(): return jsonify({'ok':True,'version':'3.0'})

@app.route('/api/auth',methods=['POST'])
def auth():
    d=request.get_json(silent=True) or {}
    ip=request.remote_addr or ''
    now=time.monotonic()
    attempts=[t for t in _login_attempts.get(ip, []) if now-t<300]
    if len(attempts)>=10: return jsonify({'ok':False,'error':'Too many attempts'}),429
    if hmac.compare_digest(str(d.get('pin','')), SERVER_PIN):
        _login_attempts.pop(ip,None)
        session.clear(); session['authenticated']=True
        return jsonify({'ok':True})
    attempts.append(now); _login_attempts[ip]=attempts
    return jsonify({'ok':False}),401

@app.route('/api/stats')
@auth_required
def stats():
    db=get_db()
    rows=db.execute("SELECT state,city,place,visited,vlogged,uploaded FROM visits").fetchall()
    total_places=sum(len(p) for sd in INDIA_PLACES.values() for p in sd['cities'].values())
    return jsonify({'ok':True,
        'visited_states':len(set(r['state'] for r in rows if r['visited'])),
        'total_states':len(INDIA_PLACES),
        'visited_places':sum(1 for r in rows if r['visited']),
        'total_places':total_places,
        'total_cities':sum(len(sd['cities']) for sd in INDIA_PLACES.values()),
        'vlogged':sum(1 for r in rows if r['vlogged']),
        'uploaded':sum(1 for r in rows if r['uploaded']),
        'pct':round(sum(1 for r in rows if r['visited'])/total_places*100,1),
    })

@app.route('/api/visits')
@auth_required
def get_visits():
    rows=get_db().execute("SELECT * FROM visits").fetchall()
    return jsonify({'ok':True,'visits':[dict(r) for r in rows]})

@app.route('/api/visit',methods=['POST'])
@auth_required
def set_visit():
    d=request.get_json(silent=True) or {}
    state,city,place=d.get('state',''),d.get('city',''),d.get('place','')
    field,value,notes=d.get('field','visited'),d.get('value',True),d.get('notes')
    if not all([state,city,place]): return jsonify({'ok':False,'error':'Missing fields'}),400
    db=get_db()
    db.execute("INSERT INTO visits (state,city,place,visited,vlogged,uploaded,notes) VALUES (?,?,?,0,0,0,'') ON CONFLICT(state,city,place) DO NOTHING",(state,city,place))
    if field in ('visited','vlogged','uploaded'):
        db.execute(f"UPDATE visits SET {field}=? WHERE state=? AND city=? AND place=?",(1 if value else 0,state,city,place))
    if notes is not None:
        db.execute("UPDATE visits SET notes=? WHERE state=? AND city=? AND place=?",(notes,state,city,place))
    db.commit()
    row=db.execute("SELECT * FROM visits WHERE state=? AND city=? AND place=?",(state,city,place)).fetchone()
    return jsonify({'ok':True,'visit':dict(row)})

@app.route('/api/notes',methods=['POST'])
@auth_required
def save_notes():
    d=request.get_json(silent=True) or {}
    db=get_db()
    db.execute("INSERT INTO visits (state,city,place,notes) VALUES (?,?,?,?) ON CONFLICT(state,city,place) DO UPDATE SET notes=excluded.notes",(d.get('state',''),d.get('city',''),d.get('place',''),d.get('notes','')))
    db.commit(); return jsonify({'ok':True})

@app.route('/api/upload',methods=['POST'])
@auth_required
def upload():
    state,city,place=request.form.get('state','Unknown'),request.form.get('city','Unknown'),request.form.get('place','Unknown')
    category,note=request.form.get('category','Uncategorized'),request.form.get('note','')
    if 'file' not in request.files: return jsonify({'ok':False,'error':'No file'}),400
    file=request.files['file']
    if not file.filename: return jsonify({'ok':False,'error':'Empty filename'}),400
    folder=Path(BASE_FOLDER)/safe(state)/safe(city)/safe(place)/safe(category)
    folder.mkdir(parents=True,exist_ok=True)
    dest=unique_path(folder,safe(Path(file.filename.replace('\\','/')).name))
    partial=folder / ('.upload-' + secrets.token_hex(16) + '.part')
    try:
        file.save(str(partial))
        os.replace(partial,dest)
    except OSError:
        partial.unlink(missing_ok=True)
        return jsonify({'ok':False,'error':'Could not save file on laptop'}),500
    size=os.path.getsize(str(dest)); db=get_db()
    db.execute("INSERT INTO videos (state,city,place,category,filename,filepath,filesize,note) VALUES (?,?,?,?,?,?,?,?)",(state,city,place,category,dest.name,str(dest),human_size(size),note))
    db.execute("INSERT INTO visits (state,city,place,uploaded) VALUES (?,?,?,1) ON CONFLICT(state,city,place) DO UPDATE SET uploaded=1",(state,city,place))
    db.commit()
    return jsonify({'ok':True,'filename':dest.name,'size':human_size(size),'path':str(dest)})

@app.route('/api/videos')
@auth_required
def get_videos():
    db=get_db(); state,city,place=request.args.get('state'),request.args.get('city'),request.args.get('place')
    q,p="SELECT * FROM videos WHERE 1=1",[]
    if state: q+=" AND state=?"; p.append(state)
    if city:  q+=" AND city=?";  p.append(city)
    if place: q+=" AND place=?"; p.append(place)
    rows=db.execute(q+" ORDER BY uploaded_at DESC",p).fetchall()
    return jsonify({'ok':True,'videos':[dict(r) for r in rows]})

@app.route('/api/browse')
@auth_required
def browse():
    base=Path(BASE_FOLDER)
    if not base.exists(): return jsonify({'ok':True,'tree':[],'base':BASE_FOLDER})
    tree=[]
    for sd in sorted(base.iterdir()):
        if not sd.is_dir(): continue
        cities=[]
        for cd in sorted(sd.iterdir()):
            if not cd.is_dir(): continue
            places=[]
            for pd in sorted(cd.iterdir()):
                if not pd.is_dir(): continue
                cats=[{'cat':cat.name,'count':len([f for f in cat.iterdir() if f.is_file()])} for cat in sorted(pd.iterdir()) if cat.is_dir()]
                if cats: places.append({'place':pd.name,'cats':cats})
            if places: cities.append({'city':cd.name,'places':places})
        if cities: tree.append({'state':sd.name,'cities':cities})
    return jsonify({'ok':True,'tree':tree,'base':BASE_FOLDER})

# ═══════════════════════════════════════════════════════════════
#  MAIN
# ═══════════════════════════════════════════════════════════════
if __name__=='__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    init_db(); Path(BASE_FOLDER).mkdir(parents=True,exist_ok=True)
    ip=get_local_ip()
    total=sum(len(p) for sd in INDIA_PLACES.values() for p in sd['cities'].values())
    cities=sum(len(sd['cities']) for sd in INDIA_PLACES.values())
    print(f"""
India Vlog Tracker v3 - running
Laptop:     http://localhost:{SERVER_PORT}
Home Wi-Fi: http://{ip}:{SERVER_PORT}
VPN:        http://10.77.0.1:{SERVER_PORT} (after WireGuard setup)
Login code: {SERVER_PIN}
Save folder: {BASE_FOLDER}
States: {len(INDIA_PLACES)}  Cities: {cities}  Places: {total}
Press Ctrl+C to stop.
""")
    if getattr(sys, 'frozen', False):
        threading.Timer(1.5, lambda: webbrowser.open(f'http://localhost:{SERVER_PORT}')).start()
    from waitress import serve
    serve(app,host='0.0.0.0',port=SERVER_PORT,threads=8,
          max_request_body_size=15*1024**3,channel_timeout=600)
