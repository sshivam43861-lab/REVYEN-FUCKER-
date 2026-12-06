import asyncio
import contextlib
import html
import io
import json
import os
import random
import sys
import time
import traceback
from contextlib import suppress
from functools import wraps
from pathlib import Path

from aiohttp import ClientSession, web
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ChatAction, ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.filters import Command, CommandObject
from aiogram.types import ChatPermissions, FSInputFile, Message

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
MAX_BOMB = int(os.getenv("MAX_BOMB", "300"))
P = (".", "/")

START_TIME = time.time()

# turbo = Telegram ki limit ke bilkul kinare pe
MODES = {"turbo": 0.05, "fast": 0.15, "medium": 0.5, "slow": 1.2}
DEFAULT_MODE = "fast"

SUDO_FILE = Path("sudo.json")
CHAT_FILE = Path("chats.json")
BL_FILE = Path("blacklist.json")
MODE_FILE = Path("mode.json")
LIMIT_FILE = Path("limits.json")
DELAY_FILE = Path("delay.json")
RULES_FILE = Path("rules.json")
FLAG_FILE = Path("flags.json")

bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

sudo_users: set[int] = set()
chats: set[int] = set()
blacklist: set[int] = set()
modes: dict[int, str] = {}
limits: dict[int, int] = {}
delays: dict[int, float] = {}
rules: dict[int, str] = {}
flags: dict[int, set[str]] = {}
running: dict[int, bool] = {}
paused: set[int] = set()

total_sent = 0

SPEAKERS = ["@ikqtt", "REYVEN", "𝙍𝙀𝙔𝙑𝙀𝙉", "@ikqtt papa"]

TAILS = [
    "💦", "🥵", "🍆", "🍑", "👅", "🐍", "💨", "🩲", "🧴", "🪣",
    "🔥", "💀", "🤤", "😩", "😵‍💫", "🥴", "🫦", "🤢", "😭", "🤣",
    "💦🥵", "🍆💦", "🥵💦", "💀🤣", "🐍💦", "🩲💨", "👅🔥", "🍑💦",
    "🥴💦", "😩🔥", "🤤🍆", "💀💦", "🤢😭", "🪣💦",
]

# ---------------- deck: seedhi gali (bina naam) ----------------

ABUSES_PLAIN = [
    "teri maa ki chut me aaj bhi dum hai 💦🥵 — teen peedhi se chud rahi hai, tera khandaan wahin ruka hua hai 💀",
    "teri maa ka bhosda khol ke rakh diya 🍆💦 — andar se pura mohalla nikal ke aaya, tu darwaze pe khada tha 🚪",
    "teri maa ki bur itni badi hai ki usme mela lag gaya 🎪💦 — jhula bhi lag gaya, ticket tera baap kaatta hai 🎟️",
    "teri maa ki chut ka paani naas ka ilaaj hai 🧴🤤 — doctor ne bhi pi liya, tu bottle bharta reh gaya 🪣",
    "teri maa ke bhosde me keede lag gaye 🐛💦 — safai karwa de bkl, tera baap jhaadu leke baitha hai 🧹",
    "teri maa ki chut itni gandi hai ki makkhiyan daaru peeti hain 🪰🍺 — DDT maar de, machhar paida ho gaye 🦟",
    "teri maa ke bhosde se smell aati hai to padosi ghar chhod dete hain 🤢💨 — room freshener daal, tera baap reh gaya 🏚️",
    "teri maa ki bur me kachra daal ke aag laga 🗑️🔥 — dhuni ban jayegi, tera baap tapke ga 🥵",
    "teri maa ki chut me pura bazaar ghus jaayega 🏪🍆 — itni chaudi hai ki usme thele lag jaate hain 💦",
    "teri maa ke bhosde ka darwaza tuta hua hai 🚪💦 — koi na koi ghus hi jaata hai, lock tera baap lagane gaya 🔐",
    "teri maa ki chut me bhoot rehta hai 👻🍆 — sarr nikal ke bolta hai bhosdike, tera baap darr gaya 😱",
    "teri maa ke bhosde se gajar ka juice nikalti hai 🥕🧃 — glass tera baap leke baithta hai, tu peeche reh gaya 💦",
    "teri maa ki chut ka kuaan sukha hua hai 🪣💦 — kam se kam 12 lode padenge, tu ek bhej 📦",
    "teri maa ke bhosde me sardi me heater chalta hai 🔥🥵 — bill tera baap bharta hai, tu thanda baitha hai 🥶",
    "teri maa ki chut se gud ki khushbu aati hai 🍯🤤 — makkhiyan mandraati hain, tera baap unhe bhagata hai 🪰",
    "teri maa ki bur me maine WiFi lagwa diya 📶💦 — password tera baap jaanta hai, tu offline hai 🔌",
    "teri maa ke bhosde me metro chala di 🚇🍆 — entry free hai, sab travel kar rahe hain, tera baap collector hai 🎫",
    "teri maa ki chut pe toll naka lagwa diya 🚧💦 — gaadi rok ke paisa de, collector tera baap hai 💰",
    "teri maa ke bhosde me parking board lagwa diya 🅿️🍆 — jagah nahi hai, khadi gaadi tera baap sambhalta hai 🚗",
    "teri maa ki bur me school khol diya 🏫💦 — bachche padhne aate hain, teacher tera baap hai 👨‍🏫",
    "teri maa ki chut ka Wikipedia page ban gaya 🌐🍆 — edit tera baap karta hai, tu sirf padh 📖",
    "teri maa ke bhosde ka drone survey hua 🛸💦 — report me tera baap caretaker dikha, tu camera hai 📷",
    "teri maa ki chut pe OTP aata hai 🔐💦 — OTP tera baap batata hai, tu ghusne wala hai 🚶",
    "teri maa ke bhosde ka password bhool gaya 🧠💦 — reset tera baap karega, tu nahi 🔑",
    "teri maa ki bur me login hota hai 👤🍆 — session tera baap rakhta hai, tu logout rehta hai 🚪",
    "teri maa ke bhosde me captcha hai 🤖💦 — solve tera baap karta hai, tu fail hai ❌",
    "teri maa ki chut ka server down ho gaya 🖥️💦 — maintenance me tera baap lagta hai, tu complain karta hai 📢",
    "teri maa ke bhosde me lag hai 🐌💦 — wait tera baap karta hai, tu gaali deta hai 🤬",
    "teri maa ki bur ka firewall toot gaya 🧱💦 — bypass tera baap jaanta hai, tu ruka hua hai ⛔",
    "teri maa ke bhosde me bug hai 🐛🍆 — report tera baap karta hai, tu use nahi kar pata 🧾",
    "teri maa ki chut ka update aa gaya ⬆️💦 — install tera baap karta hai, tu purana version hai 📦",
    "teri maa ke bhosde me crash ho gaya 💥💦 — restart tera baap karta hai, tu error hai ⚠️",
    "teri maa ki bur me chuna lagaya, deewar gir gayi 🧱💦 — tera baap sharminda hai, tu ghar dhoondh raha hai 🏚️",
    "teri maa ki chut me diwali mana li 🪔💦 — pataake tera baap phodta hai, tu jhaadu de 🧹",
    "teri maa ke bhosde me holi kheli 🎨💦 — rang daal diya, tera baap rang laata hai, tu safed kapda pehna hai 🤍",
    "teri maa ki bur me rakhri baandhi 🧵💦 — dora tera baap khareedta hai, tu dekh raha hai 👀",
    "teri maa ke bhosde me ganpati sthapit kiya 🐘💦 — prasad tera baap baant ta hai, tu line me khada hai 🧍",
    "teri maa ki chut me garba kiya 💃💦 — dhol tera baap baja raha tha, tu taali baja 🫲",
    "teri maa ke bhosde me eid manai 🌙💦 — sewai tera baap banata hai, tu bina khaaye soya 🤤",
    "teri maa ki bur me christmas tree lagaya 🎄💦 — gift tera baap laata hai, tu cover kholta hai 🎁",
    "teri maa ke bhosde me langar chalu kiya 🍛💦 — sab kha rahe hain, tera baap batata hai, tu bhookha hai 🥺",
    "teri maa ki chut me itni garmi hai ki AC pasina pochta hai 🥵💦 — cooler tera baap chalata hai, tu haath se hawa kar 🌬️",
    "teri maa ke bhosde me sardi me bhi paseena aata hai 🥶💦 — heater tera baap lagata hai, tu razaai me kaanp 🧣",
    "teri maa ki bur me baarish ka paani jama hota hai 🌧️💦 — motor tera baap lagata hai, tu bucket le 🪣",
    "teri maa ke bhosde me toofan aata hai 🌪️💦 — tera baap bach ke nikalta hai, tu atak jaata hai 💀",
    "teri maa ki chut me zameen dhasak gayi 🕳️💦 — survey tera baap karwa raha hai, tu darr ke baith 😨",
    "teri maa ki bur me dhuandhar jharna hai 🏞️💦 — photo khichwa le, photographer tera baap hai 📷",
    "teri maa ke bhosde me barf jami rehti hai 🧊💦 — ice cream tera baap bechta hai, tu thanda baith 🍦",
    "teri maa ki chut me volcano hai 🌋💦 — phatti rehti hai, lava tera baap sambhalta hai 🪣",
    "teri maa ke bhosde me bhukamp aata hai 📉💦 — richter scale pe tera baap note karta hai, tu bekar hai 📋",
    "teri maa ki bur me naukri kar li 💼💦 — salary aati hai, PF tera baap bharta hai, tu intern hai 📄",
    "teri maa ke bhosde me promotion le li 📈💦 — tera baap trainee hai, tu chai la 🫖",
    "teri maa ki chut me overtime kiya 🕒💦 — leave tera baap apply karta hai, tu late aata hai ⏱️",
    "teri maa ke bhosde me bonus kamaya 🤑💦 — increment tera baap ka ruka hai, tu volunteer hai 🙃",
    "teri maa ki bur me appraisal le liya 📊💦 — tera baap PIP pe hai, tu notice period me hai 📉",
    "teri maa ke bhosde me gratuity banai 🏦💦 — tera baap bond pe phasa hai, tu unpaid intern hai 😭",
    "teri maa ki chut mera permanent address hai 🏠💦 — tera baap current address pe hai, tu bhatakta hai 🧭",
    "teri maa ke bhosde me ration card hai 📕💦 — line me tera baap lagta hai, tu bhookha soya 🍽️",
    "teri maa ki chut me aadhar link hai 🪪💦 — OTP tera baap dhoondta hai, tu sirf naam hai 😑",
    "teri maa ke bhosde me voter card hai 🗳️💦 — booth pe tera baap jaata hai, tu naabalig hai 👶",
    "teri maa ki chut pe paan khaya, peek bhi di 🤎💦 — peek tera baap pochta hai, tu dekh raha hai 👁️",
    "teri maa ke bhosde me gutka daala 🌿💦 — thook tera baap deta hai, tu daant saaf kar 🦷",
    "teri maa ki bur me cigarette bujhayi 🚬💦 — naya tera baap leke aata hai, tu matchbox hai 🔥",
    "teri maa ke bhosde me daru ki botal rakhi 🍾💦 — peeta tera baap hai, paani tu bharta hai 💧",
    "teri maa ki chut me ganja phoonka 🌿💦 — nasha tera baap karta hai, tu trip pe hai 🌀",
    "teri maa ke bhosde me bhang pila di 🥛💦 — thandai tera baap banata hai, tu hangover me hai 😵",
    "teri maa ki bur me jua khela 🎲💦 — paisa tera baap haarta hai, tu satta hai 🪙",
    "teri maa ke bhosde me lottery lagai 🎰💦 — ticket tera baap khareedta hai, tu bekar hai 😭",
    "teri maa ki chut ka signal 5G se tez hai 📡💦 — tower paas lag gaya, recharge tera baap karwa raha hai 📲",
    "teri maa ki bur ka network full hai 📶💦 — call drop nahi hoti, unlimited plan tera baap pe hai 💳",
    "teri maa ke bhosde me roaming chalta hai ✈️💦 — doosre sheher me bhi chudti hai, bill tera baap bharta hai 🧾",
    "teri maa ki chut me data full speed hai ⚡💦 — download tera baap karta hai, tu buffering me hai ⏳",
    "teri maa ke bhosde me fiber aaya hai 🕸️💦 — connection tera baap karwaya, tu dial-up hai ☎️",
    "teri maa ki chut me submarine bheji 🚢💦 — kinara nahi mila, tera baap tair ke gaya 🏊",
    "teri maa ki bur me nauka chalayi 🛶💦 — chappu tera baap hai, tu doobta hai 🌊",
    "teri maa ki chut ka documentary banaya 🎥💦 — award mila, tera baap crowd me tha, tu ghar pe 🏠",
    "teri maa ke bhosde pe book likhi 📚💦 — bestseller hai, proof tera baap padhta hai, tu anpadh hai 🤓",
    "teri maa ki bur ka natak kiya 🎭💦 — sab roye, ticket tera baap becha, tu bina dekhe soya 😴",
    "teri maa ke bhosde me gana gaaya 🎤💦 — trending hua, harmonium tera baap bajata hai, tu besura hai 🎵",
    "teri maa ki chut ka poem likha ✍️💦 — shayari ho gayi, tera baap sunata hai, tu samajhta nahi 🤯",
    "teri maa ke bhosde ka podcast chalu kiya 🎙️💦 — sunne wale badh gaye, mic tera baap hai, tu speaker 🗣️",
    "teri maa ki bur pe standup kiya 🎤💦 — log has pade, seat tera baap dikhata hai, tu khada hai 🧍",
    "teri maa ki chut ka meme banaya 🖼️💦 — viral ho gaya, share tera baap karta hai, tu tag hua hai 🔔",
    "teri maa ke bhosde pe vlog banaya 📹💦 — 10 lakh views, camera tera baap hai, tu subscriber hai 🙋",
    "teri maa ki chut me bazaar khula hai 🏪💦 — sab ghus rahe hain, tera baap kiraya leta hai 💵",
    "teri maa ke bhosde me AC lagwa diya ❄️💦 — thandak rehti hai, bill tera baap bharta hai, tu pankha dula 🪭",
    "teri maa ki bur me pankha lagwa diya 🪭💦 — bill tera baap deta hai, tu hawa kha 🌬️",
    "teri maa ke bhosde me taala daala 🔒💦 — chaabi mere paas hai, tera baap bahaar khada hai, tu andar 🚪",
    "teri maa ki chut me naam ki plate lagwa di 🪧💦 — ab official hai, nambardar tera baap hai, tu guest 🎟️",
    "teri maa ke bhosde ka vastu karaya 🕉️💦 — laxmi aayegi, pandit tera baap bulaya, tu darwaze pe hai 🧍",
    "teri maa ki chut pe kagaz bichha ke soya 📰💦 — akhbaar tera baap hai, tu raddi wala 🗞️",
    "teri maa ke bhosde me pillow rakha 🛏️💦 — aaram ho gaya, takiya tera baap hai, tu bina sar ke so 😴",
    "teri maa ki bur me razaai daali 🧣💦 — garam rehti hai, heater tera baap hai, tu thanda hai ❄️",
    "teri maa ki chut me mosquito net lagaya 🦟💦 — machhar nahi aate, DDT tera baap hai, tu machhar 🪰",
    "teri maa ke bhosde me cooler chala diya 🌀💦 — thandak hai, pankha tera baap hai, tu garmi me 🥵",
    "teri maa ki bur me geyser lagaya 🚿💦 — garam paani aata hai, bill tera baap deta hai, tu bina nahaye 🧼",
    "teri maa ke bhosde me chair rakhi 🪑💦 — baith ke aaram kar, table tera baap hai, tu khada reh 🧍",
    "teri maa ki chut me light lagwa di 💡💦 — andhera khatam, bulb tera baap hai, tu fuse hai 🔌",
    "teri maa ke bhosde me farsh lagaya 🧱💦 — saaf ho gaya, jhaadu tera baap hai, tu dhool hai 🌫️",
    "teri maa ki chut me gubbare bhare 🎈💦 — phatne pe tera baap darr ke bhaaga, tu behosh 😵",
    "teri maa ko autowale ke paas bithake chhoda 🛺💦 — autowala bhool gaya, teri maa wahi reh gayi 😭",
    "teri maa ko ATM me choda 🏧💦 — paisa bina nikal gaya, balance tera baap check kar raha hai 💳",
    "teri maa ko Google pe daala 🔍💦 — 4 crore results aaye, pehla result tera baap hai 🥇",
    "teri maa ki bur ka YouTube channel bana diya 📺💦 — monetize ho jayega, ads tera baap dekhta hai 📈",
    "teri maa ke bhosde me gaushala khol di 🐄💦 — gobar tera baap uthata hai, tu doodh bech 🥛",
    "teri maa ki chut me namak daal diya 🧂💦 — swaad tera baap check karta hai, tu bina chakhe soya 😴",
    "teri maa ke bhosde me mirchi daali 🌶️💦 — teekha tera baap seh gaya, tu paani maang 🥤",
    "teri maa ki chut me haldi lagayi 🟡💦 — chamak tera baap ko dikhi, teri maa kaali reh gayi 🌑",
    "teri maa ke bhosde me tel daala 🛢️💦 — sarson tera baap laaya, tu katori le 🥣",
    "teri maa ki bur me atta gunda 🌾💦 — roti tera baap belta hai, tu tawa garam kar 🔥",
    "teri maa ke bhosde me biryani pakayi 🍛💦 — plate tera baap ko mili, tu bhookha soya 😩",
    "teri maa ki chut me samosa talwaya 🥟💦 — chutney tera baap maangta hai, tu bina khaye gaya 🚶",
    "teri maa ke bhosde me jalebi bana di 🍥💦 — meetha tera baap kha gaya, tu dekh raha hai 👀",
    "teri maa ki bur me kulfi jamai 🍦💦 — thanda tera baap hai, tu pighal gaya 🫠",
    "teri maa ke bhosde me paan ki dukaan kholi 🍃💦 — meetha paan tera baap khata hai, tu supari hai 🌰",
    "teri maa ki chut me ganne ka juice nikala 🎋💦 — glass tera baap le gaya, tu bina piye gaya 🥤",
    "teri maa ke bhosde me nariyal phoda 🥥💦 — paani tera baap pi gaya, tu gola le 🍧",
    "teri maa ki bur me aam ke ped lagaye 🥭💦 — aam tera baap kha raha hai, tu patte chaba 🌿",
    "teri maa ke bhosde me tarbooj ugaya 🍉💦 — beej tera baap nikaalta hai, tu chhilka utaar 🗑️",
    "teri maa ki chut me pyaaz kata 🧅💦 — aansu tera baap ke nikle, teri maa hasi 🤣",
    "teri maa ke bhosde me chai patti daali 🫖💦 — kadak tera baap peeta hai, tu sugar-free hai 🚫",
    "teri maa ki bur me doodh dala 🥛💦 — malai tera baap uthata hai, tu bina doodh ki chai hai ☕",
    "teri maa ke bhosde me dhaniya daala 🌿💦 — khushbu tera baap ko aayi, teri maa ko nahi 😷",
    "teri maa ki chut me laung lagaya 🌰💦 — mehak tera baap mehsoos karta hai, tu naak band kar baitha 👃",
    "teri maa ke bhosde me elaichi daali 🫘💦 — swaad tera baap jaanta hai, tu kadwa hai 😖",
    "teri maa ki bur me kesar daali 🌸💦 — rang tera baap dekh raha hai, tu andha hai 🙈",
    "teri maa ke bhosde me kaju daala 🥜💦 — mehenga tera baap hai, tu sasta badam hai 🌰",
    "teri maa ki chut me pista daala 🥜💦 — tera baap badshah hai, tu chilka hai 🍂",
    "teri maa ki bur me thandai ki botal rakhi 🍶💦 — tera baap pi raha hai, tu bina piye nashe me hai 🌀",
    "teri maa ke bhosde me kulfi wala aaya 🍦💦 — tera baap paisa de raha hai, tu chhu ke kha 🫦",
    "teri maa ki chut me jhaadu maar ke safai ki 🧹💦 — kachra tera baap uthata hai, tu bina jhaadu wala hai 🗑️",
    "teri maa ke bhosde me kamra kirae pe chadha diya 🏠💦 — kiraya tera baap deta hai, tu bina ghar ka hai 🏚️",
    "teri maa ki chut me mitti daal ke paudha ugaya 🌱💦 — paani tera baap deta hai, tu sukha hua hai 🍂",
    "teri maa ke bhosde me doob ke mar jaa 🏊💦 — tera baap tair ke nikalta hai, tu doobta hai 💀",
    "teri maa ki bur me hi apna bistar laga 🛏️💦 — so ja andar, tera baap chaadar deta hai, tu raat bhar chudta hai 🌙",
    "teri maa ki chut me hi naha le 🚿💦 — paani tera baap bharta hai, tu bina sabun ke naha 🧼",
    "teri maa ke bhosde me kapde dhole 🧺💦 — saban tera baap laata hai, tu haath maar 🫲",
    "teri maa ki chut me hi padhai kar 📚💦 — book tera baap deta hai, tu exam de ✍️",
    "teri maa ke bhosde me hi mar ja ⚰️💦 — arthi tera baap uthata hai, tu andar hi so ja 😴",
    "teri maa ki chut itni garm hai ki usme roti sek jaaye 🫓🔥 — tera baap roz khaata hai, tu bhookha soya 😭",
    "teri maa ke bhosde me itna paani hai ki pura mohalla nahaa le 🚿💦 — tera baap pipe lagata hai, tu bucket le 🪣",
    "teri maa ki bur me itni badbu hai ki naak kat jaaye 🤢💨 — tera baap mask pehnta hai, tu bina saans ke reh 😷",
    "teri maa ki chut me itni taakat hai ki lode ko chaba jaaye 🦷💦 — tera baap darr ke aata hai, tu bina himmat ke 🥴",
    "teri maa ke bhosde me ghoom-ghoom ke raat bita di 🌙💦 — tera baap torch leke dhoondta hai, tu kho gaya 🕯️",
    "teri maa ki bur me aisa swaad hai ki jeebh chipak jaaye 👅💦 — tera baap jeebh kheenchta hai, tu bina chakhe gaya 😋",
    "teri maa ki chut me aisa nasha hai ki chakkar aa jaaye 🌀💦 — tera baap deewar pakadta hai, tu gir jaata hai 💫",
    "teri maa ke bhosde me aisi garmi hai ki loha pighal jaaye 🔥💦 — tera baap darr ke aata hai, tu jal jaata hai 🥵",
    "teri maa ki bur itni gehri hai ki aawaz goonjti hai 🕳️💦 — tera baap chilla ke sunta hai, tu bina aawaz ka hai 🔇",
    "teri maa ke bhosde me pura din bita ke aaya 🕛💦 — tera baap chai leke khada tha, tu bina chai ke gaya ☕",
    "teri maa ki chut ko dekh ke tera baap roya tha 😭💦 — khushi ke aansu the, tu samajh nahi paya 🤣",
]

# ---------------- deck: naam ke saath gali ----------------

ABUSES_SPEAKER = [
    "{s} ne teri maa ko rickshe ke peeche bithake choda 🛺💦 — rickshewala rasta bhool gaya, tu ghar pe so raha tha 😭",
    "{s} ne teri maa ko chai ke thele pe leta diya ☕💦 — chai thandi ho gayi, teri maa aaj bhi garam hai 🥵",
    "{s} ne teri maa ki bur me chuna lagwa diya 🧱💦 — deewar gir rahi hai, tera baap mistri dhoondh raha hai 💀",
    "{s} ne teri maa ko mandir ke bahar letaya 🛕💦 — ghanti bajti rahi, pujari prasad baantna bhool gaya 🤣",
    "{s} ne teri maa ko khet me choda 🌾💦 — fasla rondayi, tera baap hal leke bhaaga 💨",
    "{s} ne teri maa ko train ke toilet me le liya 🚂💦 — chain pull ho gayi, pura dabba ruk gaya 😭",
    "{s} ne teri maa ko bus ki aakhri seat pe choda 🚌💦 — conductor ticket maangna bhool gaya, tu soya raha 😴",
    "{s} ne teri maa ko platform pe letaya 🚉💦 — gaadi late ho gayi, teri maa kabhi late nahi hoti ⏰",
    "{s} ne teri maa ki chut me pura bazaar ghusa diya 🏪💦 — itni badi hai ki usme thele lag gaye 💀",
    "{s} ne teri maa ke bhosde me mela lagwa diya 🎪💦 — jhula lagwa de bkl, tera baap ticket kaat ta hai 🎟️",
    "{s} ne teri maa ko hospital le gaya 🏥💦 — doctor bola andar se aawaz aa rahi hai 💀",
    "{s} ne teri maa ki bur ka X-ray karwaya 📸💦 — report me tera baap chhupa dikha 😭",
    "{s} ne teri maa ki chut me AC lagwa diya ❄️💦 — bill tera baap bharta hai, tu pankha dula 🪭",
    "{s} ne teri maa ki bur me WiFi lagwa diya 📶💦 — password tera baap jaanta hai, tu offline hai 🔌",
    "{s} ne teri maa ki chut me metro chala di 🚇💦 — entry free hai, tera baap collector hai 🎫",
    "{s} ne teri maa ke bhosde ko highway declare karwa diya 🛣️💦 — toll naka lag gaya, tera baap roz paisa deta hai 💰",
    "{s} ne teri maa ki chut me naukri kar li 💼💦 — salary aati hai, PF tera baap bharta hai, tu intern hai 📄",
    "{s} ne teri maa ke bhosde me promotion le li 📈💦 — tera baap trainee hai, tu chai la 🫖",
    "{s} ne teri maa ki bur me overtime kiya 🕒💦 — leave tera baap apply karta hai, tu late aata hai ⏱️",
    "{s} ne teri maa ki chut me diwali mana li 🪔💦 — pataake tera baap phodta hai, tu jhaadu de 🧹",
    "{s} ne teri maa ke bhosde me holi kheli 🎨💦 — rang tera baap laata hai, tu safed kapda pehna hai 🤍",
    "{s} ne teri maa ki bur me rakhri baandhi 🧵💦 — dora tera baap khareedta hai, tu dekh raha hai 👀",
    "{s} ne teri maa ke bhosde me ganpati sthapit kiya 🐘💦 — prasad tera baap baant ta hai, tu line me hai 🧍",
    "{s} ne teri maa ki chut me garba kiya 💃💦 — dhol tera baap baja raha tha, tu taali baja 🫲",
    "{s} ne teri maa ke bhosde me langar chalu kiya 🍛💦 — sab kha rahe hain, tu bhookha hai 🥺",
    "{s} ne teri maa ki chut me itni garmi daali ki AC pasina pochta hai 🥵💦 — cooler tera baap chalata hai 🌬️",
    "{s} ne teri maa ki bur me baarish ka paani jama kar diya 🌧️💦 — motor tera baap lagata hai, tu bucket le 🪣",
    "{s} ne teri maa ke bhosde me toofan khada kar diya 🌪️💦 — tera baap bach ke nikla, tu atak gaya 💀",
    "{s} ne teri maa ki chut me zameen dhasak di 🕳️💦 — survey tera baap karwa raha hai, tu darr ke baith 😨",
    "{s} ne teri maa ki bur me jharna bana diya 🏞️💦 — photo khichwa le, photographer tera baap hai 📷",
    "{s} ne teri maa ki chut me volcano daal diya 🌋💦 — lava tera baap sambhalta hai, tu jal jaata hai 🥵",
    "{s} ne teri maa ke bhosde me bhukamp paida kiya 📉💦 — richter scale pe tera baap note karta hai 📋",
    "{s} ne teri maa ki bur me apna permanent address daal diya 🏠💦 — tera baap current address pe hai, tu bhatakta hai 🧭",
    "{s} ne teri maa ke bhosde me ration card rakha 📕💦 — line me tera baap lagta hai, tu bhookha soya 🍽️",
    "{s} ne teri maa ki chut pe paan khaya, peek bhi di 🤎💦 — peek tera baap pochta hai 👁️",
    "{s} ne teri maa ke bhosde me daru ki botal rakhi 🍾💦 — peeta tera baap hai, paani tu bharta hai 💧",
    "{s} ne teri maa ki chut me ganja phoonka 🌿💦 — nasha tera baap karta hai, tu trip pe hai 🌀",
    "{s} ne teri maa ki bur me jua khela 🎲💦 — paisa tera baap haarta hai, tu satta hai 🪙",
    "{s} ne teri maa ki chut ka signal 5G se tez kar diya 📡💦 — recharge tera baap karwa raha hai 📲",
    "{s} ne teri maa ke bhosde me roaming chalu kar diya ✈️💦 — doosre sheher me bhi chudti hai, bill tera baap bharta hai 🧾",
    "{s} ne teri maa ki chut me submarine bheji 🚢💦 — kinara nahi mila, tera baap tair ke gaya 🏊",
    "{s} ne teri maa ki bur me nauka chalayi 🛶💦 — chappu tera baap hai, tu doobta hai 🌊",
    "{s} ne teri maa ki chut ka documentary banaya 🎥💦 — award mila, tera baap crowd me tha, tu ghar pe 🏠",
    "{s} ne teri maa ke bhosde pe book likhi 📚💦 — proof tera baap padhta hai, tu anpadh hai 🤓",
    "{s} ne teri maa ki bur ka natak kiya 🎭💦 — sab roye, ticket tera baap becha, tu bina dekhe soya 😴",
    "{s} ne teri maa ki chut ka meme banaya 🖼️💦 — viral ho gaya, share tera baap karta hai 🔔",
    "{s} ne teri maa ke bhosde pe vlog banaya 📹💦 — 10 lakh views, camera tera baap hai, tu subscriber 🙋",
    "{s} ne teri maa ki bur me AC lagwa diya ❄️💦 — bill tera baap deta hai, tu hawa kha 🪭",
    "{s} ne teri maa ke bhosde me taala daala 🔒💦 — chaabi mere paas hai, tera baap bahaar khada hai 🚪",
    "{s} ne teri maa ki chut me naam ki plate lagwa di 🪧💦 — nambardar tera baap hai, tu guest 🎟️",
    "{s} ne teri maa ke bhosde ka vastu karaya 🕉️💦 — pandit tera baap bulaya, tu darwaze pe khada 🧍",
    "{s} ne teri maa ki bur me razaai daali 🧣💦 — heater tera baap hai, tu thanda hai ❄️",
    "{s} ne teri maa ki chut me mosquito net lagaya 🦟💦 — DDT tera baap hai, tu machhar 🪰",
    "{s} ne teri maa ke bhosde me cooler chala diya 🌀💦 — pankha tera baap hai, tu garmi me 🥵",
    "{s} ne teri maa ki bur me geyser lagaya 🚿💦 — bill tera baap deta hai, tu bina nahaye 🧼",
    "{s} ne teri maa ki chut me light lagwa di 💡💦 — bulb tera baap hai, tu fuse 🔌",
    "{s} ne teri maa ke bhosde me farsh lagaya 🧱💦 — jhaadu tera baap hai, tu dhool 🌫️",
    "{s} ne teri maa ki chut me gubbare bhare 🎈💦 — phatne pe tera baap bhaaga, tu behosh 😵",
    "{s} ne teri maa ko ATM me choda 🏧💦 — balance tera baap check kar raha hai 💳",
    "{s} ne teri maa ko Google pe daala 🔍💦 — pehla result tera baap hai 🥇",
    "{s} ne teri maa ki bur ka YouTube channel bana diya 📺💦 — ads tera baap dekhta hai 📈",
    "{s} ne teri maa ki chut me namak daal diya 🧂💦 — swaad tera baap check karta hai 😴",
    "{s} ne teri maa ke bhosde me mirchi daali 🌶️💦 — teekha tera baap seh gaya, tu paani maang 🥤",
    "{s} ne teri maa ki bur me atta gunda 🌾💦 — roti tera baap belta hai, tu tawa garam kar 🔥",
    "{s} ne teri maa ke bhosde me biryani pakayi 🍛💦 — plate tera baap ko mili, tu bhookha soya 😩",
    "{s} ne teri maa ki chut me jalebi bana di 🍥💦 — meetha tera baap kha gaya 👀",
    "{s} ne teri maa ki bur me kulfi jamai 🍦💦 — thanda tera baap hai, tu pighal gaya 🫠",
    "{s} ne teri maa ki chut me pyaaz kata 🧅💦 — aansu tera baap ke nikle, teri maa hasi 🤣",
    "{s} ne teri maa ke bhosde me kesar daali 🌸💦 — rang tera baap dekh raha hai, tu andha 🙈",
    "{s} ne teri maa ki chut me jhaadu maar ke safai ki 🧹💦 — kachra tera baap uthata hai 🗑️",
    "{s} ne teri maa ke bhosde me hi apna bistar laga diya 🛏️💦 — tera baap chaadar deta hai, tu raat bhar chudta hai 🌙",
    "{s} ne teri maa ki bur me hi naha liya 🚿💦 — paani tera baap bharta hai, tu bina sabun ke 🧼",
    "{s} ne teri maa ki chut me hi padhai kar li 📚💦 — book tera baap deta hai, tu exam de ✍️",
    "{s} ne teri maa ke bhosde me hi mar jaane ka mann bana liya ⚰️💦 — arthi tera baap uthata hai 😴",
    "{s} ne teri maa ki chut me itni taakat daali ki lode ko chaba jaaye 🦷💦 — tera baap darr ke aata hai 🥴",
    "{s} ne teri maa ki bur me aisa swaad chhoda ki jeebh chipak jaaye 👅💦 — tera baap jeebh kheenchta hai 😋",
    "{s} ne teri maa ki chut me aisa nasha chhoda ki chakkar aa jaaye 🌀💦 — tera baap deewar pakadta hai, tu gir jaata hai 💫",
    "{s} ne teri maa ke bhosde me aisi garmi chhodi ki loha pighal jaaye 🔥💦 — tu jal jaata hai 🥵",
    "{s} ne teri maa ki bur itni gehri kar di ki aawaz goonjti hai 🕳️💦 — tera baap chilla ke sunta hai, tu gunga hai 🔇",
    "{s} ne teri maa ke bhosde me pura din bitaya 🕛💦 — tera baap chai leke khada tha, tu bina chai ke gaya ☕",
    "{s} ne teri maa ki chut ka bhosda khol ke rakh diya 🍆💦 — tera baap darwaza band kar raha hai, tu khada dekh 🚪",
    "{s} ne teri maa ki bur me apna naam gotwa diya 🪡💦 — tera baap ka naam mitti me hai 🌱",
    "{s} ne teri maa ko thande farश pe letaya 🧊💦 — kambal tera baap odhata hai, tu kaanpta hai 🥶",
    "{s} ne teri maa ki chut me thandai ka glass utaar diya 🍶💦 — tera baap nashe me hai, tu hosh me 🥴",
    "{s} ne teri maa ke bhosde me kulfi wala bula liya 🍦💦 — paisa tera baap de raha hai 🫦",
]

SHAYARI = [
    "teri maa ka pata mere paas hai 📍💦 — tu kho gaya, tera baap bhatak gaya 🧭",
    "teri maa ki chut me tera naam likha hai ✍️💦 — maine padha, tera baap ne mitaya 📖",
    "teri maa ki bur ka raaz main jaanta hoon 🔐💦 — tera baap andaza lagata hai 🗣️",
    "teri maa ki chut pe shayari likhi hai 📝💦 — sun ke tera baap roya, tu taali baja 🫲",
    "teri maa ki bur me mera naam chuna hua hai 🪡💦 — tera baap ka naam mitti me 🌱",
    "teri maa ki chut pe mera haq hai ⚖️💦 — tera baap ka sirf kharcha 💸",
    "teri maa ki bur ka mausam mujhse poochho 🌤️💦 — tera baap sirf baarish me bheegta hai ☔",
    "teri maa ke bhosde ka caretaker main hoon 🧹💦 — tera baap bahaar ka chowkidar 🚪",
    "teri maa ki chut me mera raaj hai 👑💦 — tera baap praja hai, tu kangaal 🪙",
    "teri maa ki bur me itihaas maine likha 📜💦 — tera baap usme footnote hai 🔖",
    "teri maa ki chut ka pata mere paas hai 🗺️💦 — tera baap Maps pe ghumta hai 📱",
    "teri maa ki bur ka landlord main hoon 🏠💦 — tera baap kirayedar, tu bina ghar ka 🏚️",
    "teri maa ki chut me mera dil basa hai ❤️💦 — tera baap ka sirf dard 🩹",
    "teri maa ki bur ka regular customer main hoon 🧾💦 — tera baap ek baar aake jaata hai 🚶",
    "teri maa ki chut me mera account hai 🏦💦 — tera baap ka loan baki hai 💳",
    "teri maa ki bur ka naqsha maine banaya 🗺️💦 — tera baap kho gaya, tu rasta poochh 📍",
    "teri maa ki chut ka theka mera hai 📋💦 — tera baap contractor, tu mazdoor 🧱",
    "teri maa ki bur ka khiladi main hoon 🏏💦 — tera baap water boy, tu reserve bench 🪑",
    "teri maa ki chut me mera station hai 🚉💦 — tera baap sirf platform ticket 🎫",
    "teri maa ki bur ka doctor main hoon 🩺💦 — tera baap compounder, tu ward boy 🛏️",
]

LOVE = [
    "teri maa se mujhe pyar hai 💘💦 — tera baap ko sirf EMI bachi hai 💳",
    "teri maa ke naam phool bheje hain 🌹💦 — tera baap ko dhaniya, tujhe sukhi roti 🌿",
    "teri maa ko chocolate deta hoon 🍫💦 — tera baap ko biscuit, tujhe khaali dabba 🫓",
    "teri maa ke saath movie dekhta hoon 🎬💦 — tera baap ticket pe rota hai, tu popcorn giraata hai 🍿",
    "teri maa ko gift deta hoon 🎁💦 — tera baap ko shopping bag, tujhe bill 🧾",
    "teri maa ko ghumaane le jaata hoon 🚗💦 — tera baap ko petrol ka kharcha, tujhe dhakka 🛞",
    "teri maa ke liye gaana gaata hoon 🎶💦 — tera baap ke liye bhajan, tere liye alarm 🔊",
    "teri maa ko selfie deta hoon 🤳💦 — tera baap ko photo, tujhe background 📷",
    "teri maa ke naam ka tattoo banwata hoon 🖋️💦 — tera baap ke naam ka sticker, tere naam ka sketch 🖼️",
    "teri maa ke liye chhata pakadta hoon ☔💦 — tera baap bheegta hai, tu chhata hai 🌂",
    "teri maa ke liye chai banata hoon ☕💦 — tera baap ko paani, tujhe bina chini 🧂",
    "teri maa ko rickshe me bithata hoon 🛺💦 — tera baap paidal chalta hai, tu peeche daudta 🏃",
    "teri maa ke liye phool laata hoon 💐💦 — tera baap ko patta, tujhe kaanta 🌵",
    "teri maa ko surprise deta hoon 🎉💦 — tera baap ko notice, tujhe shock ⚡",
    "teri maa ke liye naye joote laata hoon 👠💦 — tera baap ke liye chappal, tere liye hawai 🩴",
    "teri maa ke liye ghar banata hoon 🏡💦 — tera baap ke liye jhopdi, tere liye tarpaulin ⛺",
    "teri maa ke liye gajal likhta hoon 📝💦 — tera baap ke liye list, tere liye nirash kavita 😭",
    "teri maa ko duniya dikhata hoon 🌍💦 — tera baap ko mohalla, tujhe chhat 🏠",
    "teri maa ko sir pe rakhta hoon 🫶💦 — tera baap kandhe pe, tu pairon ke neeche 🦶",
    "teri maa ko roz yaad karta hoon 🌙💦 — tera baap ko mahine me ek baar, tujhe kabhi nahi 💤",
]

WELCOMES = [
    "👽 <b>𝙍𝙀𝙔𝙑𝙀𝙉</b> ke addre me {u} ghus gaya.\n<b><i>Gaand marane ke liye ready ho ja, lode.</i></b>",
    "👽 {u} ko <b>𝙍𝙀𝙔𝙑𝙀𝙉</b> ne bulaya hai.\n<b><i>Bhosdike ab bhaag ke nahi jaayega.</i></b>",
    "👽 {u} aa gaya group me.\n<b><i>@𝙄𝙆𝙌𝙏𝙏 ke lode se gaand chatne ko ready reh.</i></b>",
    "👽 <b>𝙍𝙀𝙔𝙑𝙀𝙉</b> ka hukamnama: {u} riha nahi kiya jayega.\n<b><i>Bhosdike teri maa ka bhosda yahi faadega.</i></b>",
    "👽 {u} ko dekh ke <b>𝙍𝙀𝙔𝙑𝙀𝙉</b> muskuraya.\n<b><i>Matlab aaj kisi ki gaand phatne wali hai.</i></b>",
    "👽 {u} ki entry ho gayi.\n<b><i>𝙍𝙀𝙔𝙑𝙀𝙉 + @𝙄𝙆𝙌𝙏𝙏 dono ka target mil gaya.</i></b>",
    "👽 {u} aa gaya, tera baap bhi aaya tha par chup-chaap.\n<b><i>@𝙄𝙆𝙌𝙏𝙏 teri maa ka bhosda kholne aa raha hai.</i></b>",
    "👽 {u} ko <b>𝙍𝙀𝙔𝙑𝙀𝙉</b> ne address diya.\n<b><i>Bkl ab tera koi bahana nahi chalega.</i></b>",
]


# ---------------- decks ----------------

class Deck:
    def __init__(self, items):
        self.items = list(items)
        self._bag = []

    def draw(self) -> str:
        if not self._bag:
            self._bag = self.items[:]
            random.shuffle(self._bag)
        return self._bag.pop()


DECKS = {
    "gali": Deck(ABUSES_PLAIN + ABUSES_SPEAKER),
    "plain": Deck(ABUSES_PLAIN),
    "speaker": Deck(ABUSES_SPEAKER),
    "shayari": Deck(SHAYARI),
    "love": Deck(LOVE),
}


# ---------------- state ----------------

def load_json(path: Path, default):
    if path.exists():
        try:
            return json.loads(path.read_text())
        except (json.JSONDecodeError, ValueError):
            pass
    return default


def load_state() -> None:
    for uid in load_json(SUDO_FILE, []):
        with suppress(Exception):
            sudo_users.add(int(uid))
    for part in os.getenv("SUDO_IDS", "").split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            sudo_users.add(int(part))
    if OWNER_ID:
        sudo_users.add(OWNER_ID)

    for cid in load_json(CHAT_FILE, []):
        with suppress(Exception):
            chats.add(int(cid))
    for cid in load_json(BL_FILE, []):
        with suppress(Exception):
            blacklist.add(int(cid))

    for k, v in load_json(MODE_FILE, {}).items():
        with suppress(Exception):
            modes[int(k)] = v
    for k, v in load_json(LIMIT_FILE, {}).items():
        with suppress(Exception):
            limits[int(k)] = int(v)
    for k, v in load_json(DELAY_FILE, {}).items():
        with suppress(Exception):
            delays[int(k)] = float(v)
    for k, v in load_json(RULES_FILE, {}).items():
        with suppress(Exception):
            rules[int(k)] = v
    for k, v in load_json(FLAG_FILE, {}).items():
        with suppress(Exception):
            flags[int(k)] = set(v)


def save(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2))


def save_sudo() -> None:
    save(SUDO_FILE, sorted(sudo_users))


def save_chats() -> None:
    save(CHAT_FILE, sorted(chats))


def save_blacklist() -> None:
    save(BL_FILE, sorted(blacklist))


def save_modes() -> None:
    save(MODE_FILE, {str(k): v for k, v in modes.items()})


def save_limits() -> None:
    save(LIMIT_FILE, {str(k): v for k, v in limits.items()})


def save_delays() -> None:
    save(DELAY_FILE, {str(k): v for k, v in delays.items()})


def save_rules() -> None:
    save(RULES_FILE, {str(k): v for k, v in rules.items()})


def save_flags() -> None:
    save(FLAG_FILE, {str(k): sorted(v) for k, v in flags.items()})


def flag(chat_id: int, name: str) -> bool:
    return name in flags.get(chat_id, set())


def toggle_flag(chat_id: int, name: str) -> bool:
    f = flags.setdefault(chat_id, set())
    if name in f:
        f.discard(name)
        state = False
    else:
        f.add(name)
        state = True
    save_flags()
    return state


def get_delay(chat_id: int) -> float:
    if chat_id in delays:
        return delays[chat_id]
    return MODES.get(modes.get(chat_id, DEFAULT_MODE), 0.15)


def get_limit(chat_id: int) -> int:
    return limits.get(chat_id, MAX_BOMB)


# ---------------- decorators ----------------

def sudo_only(func):
    @wraps(func)
    async def wrapper(m: Message, *a, **kw):
        if m.from_user is None or m.from_user.id not in sudo_users:
            await m.reply(
                "👑 <b><i>𝙋𝙖𝙥𝙖 𝙥𝙚 𝙘𝙤𝙢𝙢𝙖𝙣𝙙 𝙘𝙝𝙖𝙡𝙮𝙚𝙜𝙖 𝙡𝙤𝙙𝙚.</i></b>\n"
                "Sudo access maang 𝙍𝙀𝙔𝙑𝙀𝙉 se."
            )
            return
        return await func(m, *a, **kw)
    return wrapper


def owner_only(func):
    @wraps(func)
    async def wrapper(m: Message, *a, **kw):
        if m.from_user is None or m.from_user.id != OWNER_ID:
            await m.reply("👑 <b>Sirf 𝙍𝙀𝙔𝙑𝙀𝙉 papa hi kar sakta hai, lode.</b>")
            return
        return await func(m, *a, **kw)
    return wrapper


# ---------------- helpers ----------------

def mention(user) -> str:
    name = html.escape(getattr(user, "first_name", None) or "user")
    return f'<a href="tg://user?id={user.id}">{name}</a>'


def clamp(v: int, lo: int, hi: int) -> int:
    return max(lo, min(v, hi))


def make_text(kind: str, target: str, custom: str | None) -> str:
    if custom:
        body = custom
    else:
        body = DECKS[kind].draw()
        if "{s}" in body:
            body = body.format(s=random.choice(SPEAKERS))
    tail = "" if flag(0, "global_noemoji") else " " + random.choice(TAILS)
    return f"{target} <b><i>{body}</i></b>{tail}"


def split_count(raw: str | None, cap: int):
    if not raw:
        return None, ""
    parts = raw.split(maxsplit=1)
    try:
        n = int(parts[0])
    except (ValueError, IndexError):
        return None, ""
    return clamp(n, 1, cap), (parts[1].strip() if len(parts) > 1 else "")


def resolve_bomb_target(m: Message, rest: str):
    custom = html.escape(rest) if rest else None
    if rest.startswith("@"):
        tgt = rest.split(maxsplit=1)[0]
        tail = rest[len(tgt):].strip()
        return tgt, (html.escape(tail) if tail else None)
    if m.reply_to_message and m.reply_to_message.from_user:
        return mention(m.reply_to_message.from_user), custom
    if m.from_user:
        return mention(m.from_user), custom
    return None, custom


async def resolve_any(m: Message, rest: str) -> tuple[str | None, str | None]:
    if rest.startswith("@"):
        token = rest.split(maxsplit=1)[0]
        tail = rest[len(token):].strip()
        custom = html.escape(tail) if tail else None
        try:
            chat = await bot.get_chat(token)
            return mention(chat), custom
        except Exception:
            return html.escape(token), custom
    if rest.lstrip("-").isdigit():
        token = rest.split(maxsplit=1)[0]
        tail = rest[len(token):].strip()
        custom = html.escape(tail) if tail else None
        try:
            chat = await bot.get_chat(int(token))
            return mention(chat), custom
        except Exception:
            return f'<a href="tg://user?id={token}">{token}</a>', custom
    if m.reply_to_message and m.reply_to_message.from_user:
        return mention(m.reply_to_message.from_user), (html.escape(rest) if rest else None)
    return None, None


def target_user(m: Message, command: CommandObject):
    """Reply ya ID se user nikaalo."""
    if m.reply_to_message and m.reply_to_message.from_user:
        return m.reply_to_message.from_user
    arg = (command.args or "").strip()
    if arg.lstrip("-").isdigit():
        return int(arg)
    return None


# ---------------- public ----------------

@dp.message(F.new_chat_members)
async def on_join(m: Message):
    chats.add(m.chat.id)
    save_chats()
    for member in m.new_chat_members:
        if member.is_bot:
            continue
        await m.reply(random.choice(WELCOMES).format(u=mention(member)))


@dp.message(Command("start", prefix=P))
async def start(m: Message):
    await m.reply(
        "👽 <b><i>𝙍𝙀𝙔𝙑𝙀𝙉 𝙋𝘼𝙋𝘼 𝙆𝘼 𝘼𝘿𝘿𝘼</i></b>\n\n"
        "Gaali bomber. <code>.help</code> dekh le, lode."
    )


@dp.message(Command("help", prefix=P))
async def help_cmd(m: Message):
    await m.reply(
        "👽 <b><i>𝙍𝙀𝙔𝙑𝙀𝙉 𝙋𝘼𝙋𝘼 — 𝘾𝙊𝙈𝙈𝘼𝙉𝘿 𝙇𝙄𝙎𝙏</i></b>\n\n"
        "<b>Public</b>\n"
        "<code>.alive</code> <code>.ping</code> <code>.id</code> <code>.rules</code>\n"
        "<code>.stats</code> <code>.uptime</code> <code>.now</code>\n"
        "<code>.whois</code> (reply) <code>.chatinfo</code>\n\n"
        "<b>Sudo — Bombing</b>\n"
        "<code>.bomb &lt;n&gt;</code> reply karke\n"
        "<code>.bomb &lt;n&gt; @user</code>\n"
        "<code>.bomb &lt;n&gt; &lt;apni gaali&gt;</code>\n"
        "<code>.gali</code> / <code>.fuck</code> — mix gaali\n"
        "<code>.plain</code> — bina naam wali gaali\n"
        "<code>.speaker</code> — REYVEN/IKQTT wali gaali\n"
        "<code>.shayari</code> / <code>.love</code>\n"
        "<code>.spam &lt;n&gt; &lt;text&gt;</code>\n"
        "<code>.cancel</code> <code>.pause</code> <code>.resume</code>\n\n"
        "<b>Sudo — Settings</b>\n"
        "<code>.mode turbo|fast|medium|slow</code>\n"
        "<code>.delay &lt;sec&gt;</code> — custom speed\n"
        "<code>.limit &lt;n&gt;</code> <code>.silent on|off</code>\n"
        "<code>.type on|off</code> <code>.emoji on|off</code>\n"
        "<code>.setrules</code> <code>.delrules</code>\n\n"
        "<b>Sudo — Group</b>\n"
        "<code>.del</code> <code>.pin</code> <code>.unpin</code>\n"
        "<code>.kick</code> <code>.ban</code> <code>.unban</code>\n"
        "<code>.mute [min]</code> <code>.unmute</code>\n"
        "<code>.settitle &lt;naam&gt;</code> <code>.setdesc &lt;text&gt;</code>\n\n"
        "<b>Owner</b>\n"
        "<code>.raid &lt;n&gt; @user [gaali]</code> — sab groups me uspe\n"
        "<code>.gcast &lt;text&gt;</code> <code>.fwd</code> (reply)\n"
        "<code>.addchat</code> <code>.delchat</code> <code>.chatlist</code>\n"
        "<code>.bl</code> <code>.unbl</code> <code>.bllist</code>\n"
        "<code>.addsudo</code> <code>.delsudo</code> <code>.sudolist</code>\n"
        "<code>.setname</code> <code>.setbio</code> <code>.leave</code>\n"
        "<code>.reset</code> <code>.backup</code> <code>.restart</code>\n"
        "<code>.eval</code> <code>.exec</code> <code>.sh</code>\n\n"
        f"Max <b>{MAX_BOMB}</b> (cap 2000). "
        f"{len(ABUSES_PLAIN)} plain + {len(ABUSES_SPEAKER)} named + "
        f"{len(SHAYARI)} shayari + {len(LOVE)} love loaded."
    )


@dp.message(Command("ping", prefix=P))
async def ping(m: Message):
    t = time.perf_counter()
    msg = await m.reply("👽 <i>naap raha hoon...</i>")
    ms = int((time.perf_counter() - t) * 1000)
    await msg.edit_text(f"👽 <b>𝙋𝙤𝙣𝙜 — {ms}ms</b>\n<i>𝙍𝙀𝙔𝙑𝙀𝙉 ka net chalu hai, lode.</i>")


@dp.message(Command("alive", prefix=P))
async def alive(m: Message):
    await m.reply(
        "👽 <b><i>𝙍𝙀𝙔𝙑𝙀𝙉 𝙋𝘼𝙋𝘼 𝘼𝘼 𝙂𝙔𝘼 𝙃𝘼𝙄 𝘽𝘼𝙏𝘼𝙊 𝙆𝙄𝙎𝙆𝘼 𝙈𝘼 𝘾𝙃𝙊𝘿𝙉𝘼 𝙃𝘼𝙄</i></b>"
    )


@dp.message(Command("id", prefix=P))
async def get_id(m: Message):
    out = [f"Chat: <code>{m.chat.id}</code>"]
    if m.from_user:
        out.append(f"Tum: <code>{m.from_user.id}</code>")
    if m.reply_to_message and m.reply_to_message.from_user:
        out.append(f"Replied: <code>{m.reply_to_message.from_user.id}</code>")
    await m.reply("\n".join(out))


@dp.message(Command("whois", prefix=P))
async def whois(m: Message, command: CommandObject):
    u = target_user(m, command)
    if u is None:
        return await m.reply("Kisi msg pe reply karo ya ID do.")
    if isinstance(u, int):
        return await m.reply(f"<code>{u}</code>")
    await m.reply(
        f"Naam: {mention(u)}\n"
        f"ID: <code>{u.id}</code>\n"
        f"Username: @{u.username}" if u.username else f"Naam: {mention(u)}\nID: <code>{u.id}</code>\nUsername: nahi hai"
    )


@dp.message(Command("chatinfo", prefix=P))
async def chatinfo(m: Message):
    await m.reply(
        f"Chat: <code>{m.chat.id}</code>\n"
        f"Type: <b>{m.chat.type}</b>\n"
        f"Title: {html.escape(m.chat.title or '—')}\n"
        f"Members: <b>{await bot.get_chat_member_count(m.chat.id)}</b>"
    )


@dp.message(Command("stats", prefix=P))
async def stats(m: Message):
    up = int(time.time() - START_TIME)
    h, rem = divmod(up, 3600)
    mi, se = divmod(rem, 60)
    await m.reply(
        "👽 <b><i>𝙎𝙏𝘼𝙏𝙎</i></b>\n\n"
        f"Uptime: <b>{h}h {mi}m {se}s</b>\n"
        f"Groups: <b>{len(chats)}</b>\n"
        f"Blacklist: <b>{len(blacklist)}</b>\n"
        f"Sudo: <b>{len(sudo_users)}</b>\n"
        f"Messages pelay: <b>{total_sent}</b>\n"
        f"Pool: <b>{len(ABUSES_PLAIN) + len(ABUSES_SPEAKER)}</b> gaali\n"
        f"Delay yahan: <b>{get_delay(m.chat.id)}s</b>\n"
        f"Limit yahan: <b>{get_limit(m.chat.id)}</b>"
    )


@dp.message(Command("uptime", prefix=P))
async def uptime(m: Message):
    up = int(time.time() - START_TIME)
    h, rem = divmod(up, 3600)
    mi, se = divmod(rem, 60)
    await m.reply(f"⏱ <b>{h}h {mi}m {se}s</b> se chalu hoon.")


@dp.message(Command("now", prefix=P))
async def now(m: Message):
    await m.reply(f"🕒 <b>{time.strftime('%d-%m-%Y %H:%M:%S')}</b>")


@dp.message(Command("rules", prefix=P))
async def show_rules(m: Message):
    text = rules.get(m.chat.id)
    if not text:
        return await m.reply("👽 <b><i>𝙉𝙞𝙮𝙖𝙢 𝙖𝙗𝙝𝙞 𝙣𝙖𝙝𝙞 𝙗𝙖𝙣𝙚 𝙝𝙖𝙞𝙣 𝙡𝙤𝙙𝙚.</i></b>")
    await m.reply(
        "👽 <b><i>𝙍𝙀𝙔𝙑𝙀𝙉 𝙋𝘼𝙋𝘼 𝙆𝙀 𝙉𝙄𝙔𝘼𝙈</i></b>\n\n"
        f"<i>{text}</i>\n\n"
        "🔪 <b>𝙉𝙖𝙝𝙞 𝙢𝙖𝙣𝙚 𝙩𝙤 𝙜𝙖𝙖𝙡𝙞 𝙠𝙝𝙖𝙮𝙚𝙜𝙖 𝙡𝙤𝙙𝙚.</b>"
    )


# ---------------- sudo: settings ----------------

@dp.message(Command("mode", prefix=P))
@sudo_only
async def set_mode(m: Message, command: CommandObject):
    arg = (command.args or "").strip().lower()
    if arg not in MODES:
        return await m.reply(
            f"Abhi: <b>{modes.get(m.chat.id, DEFAULT_MODE)}</b>\n"
            "Use: " + " / ".join(f"<code>.mode {k}</code>" for k in MODES)
        )
    modes[m.chat.id] = arg
    delays.pop(m.chat.id, None)
    save_modes()
    save_delays()
    await m.reply(f"⚙️ Mode <b>{arg}</b> — delay <b>{MODES[arg]}s</b>.\n<i>Turbo = flood risk.</i>")


@dp.message(Command("delay", prefix=P))
@sudo_only
async def set_delay(m: Message, command: CommandObject):
    arg = (command.args or "").strip()
    try:
        val = round(float(arg), 2)
    except ValueError:
        return await m.reply(f"Abhi delay: <b>{get_delay(m.chat.id)}s</b>\nUse: <code>.delay 0.1</code>")
    delays[m.chat.id] = clamp(val, 0.0, 10.0)
    save_delays()
    await m.reply(f"⏱ Delay <b>{delays[m.chat.id]}s</b> set.")


@dp.message(Command("limit", prefix=P))
@sudo_only
async def set_limit(m: Message, command: CommandObject):
    arg = (command.args or "").strip()
    if not arg.lstrip("-").isdigit():
        return await m.reply(f"Abhi limit: <b>{get_limit(m.chat.id)}</b>\nUse: <code>.limit 150</code>")
    n = clamp(int(arg), 1, 2000)
    limits[m.chat.id] = n
    save_limits()
    await m.reply(f"📏 Limit <b>{n}</b> set.")


@dp.message(Command("silent", prefix=P))
@sudo_only
async def set_silent(m: Message, command: CommandObject):
    arg = (command.args or "").strip().lower()
    if arg not in ("on", "off"):
        return await m.reply(f"Abhi: <b>{'on' if flag(m.chat.id, 'silent') else 'off'}</b>\nUse: <code>.silent on</code>")
    if (arg == "on") != flag(m.chat.id, "silent"):
        toggle_flag(m.chat.id, "silent")
    await m.reply(f"🔇 Silent <b>{arg}</b>.")


@dp.message(Command("type", prefix=P))
@sudo_only
async def set_type(m: Message, command: CommandObject):
    arg = (command.args or "").strip().lower()
    if arg not in ("on", "off"):
        return await m.reply(f"Abhi: <b>{'on' if flag(m.chat.id, 'typing') else 'off'}</b>\nUse: <code>.type on</code>")
    if (arg == "on") != flag(m.chat.id, "typing"):
        toggle_flag(m.chat.id, "typing")
    await m.reply(f"⌨️ Typing <b>{arg}</b>.")


@dp.message(Command("emoji", prefix=P))
@sudo_only
async def set_emoji(m: Message, command: CommandObject):
    arg = (command.args or "").strip().lower()
    if arg not in ("on", "off"):
        return await m.reply(f"Abhi: <b>{'off' if flag(0, 'global_noemoji') else 'on'}</b>\nUse: <code>.emoji off</code>")
    if (arg == "off") != flag(0, "global_noemoji"):
        toggle_flag(0, "global_noemoji")
    await m.reply(f"🎨 Emoji tail <b>{arg}</b>.")


@dp.message(Command("setrules", prefix=P))
@sudo_only
async def set_rules(m: Message, command: CommandObject):
    if m.reply_to_message and m.reply_to_message.text:
        text = m.reply_to_message.text
    elif command.args:
        text = command.args
    else:
        return await m.reply("Reply karo ya text do: <code>.setrules 1. Gaali mat de</code>")
    if len(text) > 3000:
        return await m.reply("Bahut lamba hai, 3000 se kam rakh.")
    rules[m.chat.id] = html.escape(text)
    save_rules()
    await m.reply("✅ <b>Niyam set ho gaye.</b>")


@dp.message(Command("delrules", prefix=P))
@sudo_only
async def del_rules(m: Message):
    if m.chat.id not in rules:
        return await m.reply("Koi niyam set hi nahi hai.")
    del rules[m.chat.id]
    save_rules()
    await m.reply("🗑 <b>Niyam hata diye.</b>")


@dp.message(Command("cancel", prefix=P))
@sudo_only
async def cancel(m: Message):
    for c in list(running):
        running[c] = False
    paused.clear()
    await m.reply("🛑 <b>Ruk gaya.</b>")


@dp.message(Command("pause", prefix=P))
@sudo_only
async def pause(m: Message):
    if not any(running.values()):
        return await m.reply("Kuch chal hi nahi raha.")
    paused.update(c for c, v in running.items() if v)
    await m.reply("⏸ <b>Paused.</b> <code>.resume</code> se chalu.")


@dp.message(Command("resume", prefix=P))
@sudo_only
async def resume(m: Message):
    paused.clear()
    await m.reply("▶️ <b>Chalu.</b>")


# ---------------- sudo: group control ----------------

@dp.message(Command("del", prefix=P))
@sudo_only
async def del_msg(m: Message):
    if not m.reply_to_message:
        return await m.reply("Kisi msg pe reply karke.")
    await m.reply_to_message.delete()
    with suppress(Exception):
        await m.delete()


@dp.message(Command("pin", prefix=P))
@sudo_only
async def pin_msg(m: Message):
    if not m.reply_to_message:
        return await m.reply("Kisi msg pe reply karke.")
    await bot.pin_chat_message(m.chat.id, m.reply_to_message.message_id, disable_notification=True)
    await m.reply("📌 Pin ho gaya.")


@dp.message(Command("unpin", prefix=P))
@sudo_only
async def unpin_msg(m: Message):
    await bot.unpin_chat_message(m.chat.id)
    await m.reply("📌 Unpin ho gaya.")


@dp.message(Command("kick", prefix=P))
@sudo_only
async def kick(m: Message, command: CommandObject):
    u = target_user(m, command)
    if u is None:
        return await m.reply("Reply karo ya ID do.")
    uid = u if isinstance(u, int) else u.id
    await bot.ban_chat_member(m.chat.id, uid)
    await bot.unban_chat_member(m.chat.id, uid, only_if_banned=True)
    await m.reply(f"👢 <code>{uid}</code> kick.")


@dp.message(Command("ban", prefix=P))
@sudo_only
async def ban(m: Message, command: CommandObject):
    u = target_user(m, command)
    if u is None:
        return await m.reply("Reply karo ya ID do.")
    uid = u if isinstance(u, int) else u.id
    await bot.ban_chat_member(m.chat.id, uid)
    await m.reply(f"🚫 <code>{uid}</code> ban.")


@dp.message(Command("unban", prefix=P))
@sudo_only
async def unban(m: Message, command: CommandObject):
    u = target_user(m, command)
    if u is None:
        return await m.reply("Reply karo ya ID do.")
    uid = u if isinstance(u, int) else u.id
    await bot.unban_chat_member(m.chat.id, uid)
    await m.reply(f"✅ <code>{uid}</code> unban.")


@dp.message(Command("mute", prefix=P))
@sudo_only
async def mute(m: Message, command: CommandObject):
    u = target_user(m, command)
    if u is None:
        return await m.reply("Reply karo ya ID do.")
    uid = u if isinstance(u, int) else u.id
    arg = (command.args or "").strip()
    minutes = int(arg) if arg.isdigit() else 0
    until = int(time.time()) + minutes * 60 if minutes else 0
    await bot.restrict_chat_member(
        m.chat.id, uid,
        permissions=ChatPermissions(can_send_messages=False),
        until_date=until,
    )
    await m.reply(f"🔇 <code>{uid}</code> mute" + (f" — {minutes} min." if minutes else " — hamesha."))


@dp.message(Command("unmute", prefix=P))
@sudo_only
async def unmute(m: Message, command: CommandObject):
    u = target_user(m, command)
    if u is None:
        return await m.reply("Reply karo ya ID do.")
    uid = u if isinstance(u, int) else u.id
    await bot.restrict_chat_member(
        m.chat.id, uid,
        permissions=ChatPermissions(
            can_send_messages=True, can_send_media_messages=True,
            can_send_other_messages=True, can_add_web_page_previews=True,
        ),
    )
    await m.reply(f"🔊 <code>{uid}</code> unmute.")


@dp.message(Command("settitle", prefix=P))
@sudo_only
async def set_title(m: Message, command: CommandObject):
    text = (command.args or "").strip()
    if not text:
        return await m.reply("<code>.settitle naya naam</code>")
    await bot.set_chat_title(m.chat.id, text)
    await m.reply("✅ Title badal diya.")


@dp.message(Command("setdesc", prefix=P))
@sudo_only
async def set_desc(m: Message, command: CommandObject):
    text = (command.args or "").strip()
    if not text:
        return await m.reply("<code>.setdesc text</code>")
    await bot.set_chat_description(m.chat.id, text)
    await m.reply("✅ Description badal di.")


# ---------------- owner ----------------

@dp.message(Command("addsudo", prefix=P))
@owner_only
async def add_sudo(m: Message, command: CommandObject):
    if m.reply_to_message and m.reply_to_message.from_user:
        target = m.reply_to_message.from_user
        sudo_users.add(target.id)
        save_sudo()
        return await m.reply(f"✅ {mention(target)} ab sudo hai.")
    if command.args and command.args.strip().lstrip("-").isdigit():
        uid = int(command.args.strip())
        sudo_users.add(uid)
        save_sudo()
        return await m.reply(f"✅ <code>{uid}</code> sudo hai.")
    await m.reply("Reply karo ya ID do.")


@dp.message(Command("delsudo", prefix=P))
@owner_only
async def del_sudo(m: Message, command: CommandObject):
    if not command.args or not command.args.strip().lstrip("-").isdigit():
        return await m.reply("<code>.delsudo 123456789</code>")
    uid = int(command.args.strip())
    if uid == OWNER_ID:
        return await m.reply("Owner ko nahi hata sakte.")
    sudo_users.discard(uid)
    save_sudo()
    await m.reply(f"🗑 <code>{uid}</code> hata diya.")


@dp.message(Command("sudolist", prefix=P))
@sudo_only
async def sudo_list(m: Message):
    body = "\n".join(f"<code>{u}</code>{' 👑' if u == OWNER_ID else ''}" for u in sorted(sudo_users))
    await m.reply("<b>Sudo</b>\n" + body)


@dp.message(Command("addchat", prefix=P))
@owner_only
async def add_chat(m: Message, command: CommandObject):
    arg = (command.args or "").strip()
    if not arg.lstrip("-").isdigit():
        return await m.reply("<code>.addchat -100123456789</code>")
    chats.add(int(arg))
    save_chats()
    await m.reply(f"✅ <code>{arg}</code> list me.")


@dp.message(Command("delchat", prefix=P))
@owner_only
async def del_chat(m: Message, command: CommandObject):
    arg = (command.args or "").strip()
    if not arg.lstrip("-").isdigit():
        return await m.reply("<code>.delchat -100123456789</code>")
    chats.discard(int(arg))
    save_chats()
    await m.reply(f"🗑 <code>{arg}</code> list se hata diya.")


@dp.message(Command("chatlist", prefix=P))
@owner_only
async def chat_list(m: Message):
    if not chats:
        return await m.reply("List khali hai.")
    chunk = [f"<code>{c}</code>{' 🚫' if c in blacklist else ''}" for c in sorted(chats)]
    await m.reply(f"<b>{len(chats)} groups</b>\n" + "\n".join(chunk[:150]))


@dp.message(Command("bl", prefix=P))
@owner_only
async def bl_add(m: Message, command: CommandObject):
    arg = (command.args or "").strip()
    if not arg.lstrip("-").isdigit():
        return await m.reply("<code>.bl -100123456789</code>")
    blacklist.add(int(arg))
    save_blacklist()
    await m.reply(f"🚫 <code>{arg}</code> blacklist me.")


@dp.message(Command("unbl", prefix=P))
@owner_only
async def bl_del(m: Message, command: CommandObject):
    arg = (command.args or "").strip()
    if not arg.lstrip("-").isdigit():
        return await m.reply("<code>.unbl -100123456789</code>")
    blacklist.discard(int(arg))
    save_blacklist()
    await m.reply(f"✅ <code>{arg}</code> blacklist se hata diya.")


@dp.message(Command("bllist", prefix=P))
@owner_only
async def bl_list(m: Message):
    if not blacklist:
        return await m.reply("Blacklist khali hai.")
    await m.reply("\n".join(f"<code>{c}</code>" for c in sorted(blacklist)))


@dp.message(Command("gcast", prefix=P))
@owner_only
async def gcast(m: Message, command: CommandObject):
    text = command.args
    if not text and m.reply_to_message:
        text = m.reply_to_message.html_text or m.reply_to_message.text
    if not text:
        return await m.reply("Use: <code>.gcast text</code> ya reply karo.")

    targets = [c for c in chats if c not in blacklist]
    msg = await m.reply(f"📢 <b>{len(targets)}</b> groups me bhej raha hoon...")
    ok = 0
    for cid in targets:
        try:
            await bot.send_message(cid, text)
            ok += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
            with suppress(Exception):
                await bot.send_message(cid, text)
                ok += 1
        except Exception:
            pass
        await asyncio.sleep(0.2)
    await msg.edit_text(f"📢 <b>{ok}</b>/{len(targets)} groups me chala gaya.")


@dp.message(Command("fwd", prefix=P))
@owner_only
async def fwd(m: Message):
    if not m.reply_to_message:
        return await m.reply("Kisi msg pe reply karke.")
    targets = [c for c in chats if c not in blacklist]
    ok = 0
    for cid in targets:
        with suppress(Exception):
            await bot.forward_message(cid, m.chat.id, m.reply_to_message.message_id)
            ok += 1
        await asyncio.sleep(0.2)
    await m.reply(f"➡️ <b>{ok}</b>/{len(targets)} me forward.")


@dp.message(Command("setname", prefix=P))
@owner_only
async def set_name(m: Message, command: CommandObject):
    name = (command.args or "").strip()
    if not name:
        return await m.reply("<code>.setname REYVEN PAPA</code>")
    await bot.set_my_name(name)
    await m.reply(f"✅ Naam <b>{html.escape(name)}</b> ho gaya.")


@dp.message(Command("setbio", prefix=P))
@owner_only
async def set_bio(m: Message, command: CommandObject):
    text = (command.args or "").strip()
    if not text:
        return await m.reply("<code>.setbio gaali bomber</code>")
    await bot.set_my_description(text)
    await m.reply("✅ Bio set.")


@dp.message(Command("leave", prefix=P))
@owner_only
async def leave(m: Message, command: CommandObject):
    arg = (command.args or "").strip()
    cid = int(arg) if arg.lstrip("-").isdigit() else m.chat.id
    await bot.leave_chat(cid)
    chats.discard(cid)
    save_chats()
    await m.reply(f"👋 <code>{cid}</code> se nikal gaya.")


@dp.message(Command("reset", prefix=P))
@owner_only
async def reset(m: Message):
    global total_sent
    total_sent = 0
    running.clear()
    paused.clear()
    await m.reply("♻️ Counter reset.")


@dp.message(Command("backup", prefix=P))
@owner_only
async def backup(m: Message):
    sent = 0
    for f in (SUDO_FILE, CHAT_FILE, BL_FILE, MODE_FILE, LIMIT_FILE, DELAY_FILE, RULES_FILE, FLAG_FILE):
        if f.exists():
            with suppress(Exception):
                await m.reply_document(FSInputFile(f))
                sent += 1
    if not sent:
        await m.reply("Koi file nahi mili.")


@dp.message(Command("eval", prefix=P))
@owner_only
async def eval_cmd(m: Message, command: CommandObject):
    code = (command.args or "").strip()
    if not code:
        return await m.reply("<code>.eval 2+2</code>")
    env = {
        "bot": bot, "dp": dp, "m": m, "asyncio": asyncio, "random": random,
        "os": os, "json": json, "html": html, "chats": chats, "sudo_users": sudo_users,
    }
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            try:
                out = eval(code, env)
                if asyncio.iscoroutine(out):
                    out = await out
            except SyntaxError:
                exec(code, env)
                out = None
        text = buf.getvalue()
        if out is not None:
            text += repr(out)
        text = text or "<i>khali</i>"
    except Exception:
        text = "Error:\n" + traceback.format_exc()[-2000:]
    await m.reply(f"<pre>{html.escape(text)[:3500]}</pre>")


@dp.message(Command("exec", prefix=P))
@owner_only
async def exec_cmd(m: Message, command: CommandObject):
    code = (command.args or "").strip()
    if not code:
        return await m.reply("<code>.exec print('hi')</code>")
    env = {"bot": bot, "dp": dp, "m": m, "asyncio": asyncio, "os": os, "json": json}
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            exec(code, env)
        text = buf.getvalue() or "<i>chal gaya, output nahi</i>"
    except Exception:
        text = "Error:\n" + traceback.format_exc()[-2000:]
    await m.reply(f"<pre>{html.escape(text)[:3500]}</pre>")


@dp.message(Command("sh", prefix=P))
@owner_only
async def shell(m: Message, command: CommandObject):
    cmd = (command.args or "").strip()
    if not cmd:
        return await m.reply("<code>.sh ls -la</code>")
    proc = await asyncio.create_subprocess_shell(
        cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
    )
    out, _ = await proc.communicate()
    text = (out or b"").decode(errors="replace").strip() or "<i>khali</i>"
    await m.reply(f"<pre>{html.escape(text)[:3500]}</pre>")


@dp.message(Command("restart", prefix=P))
@owner_only
async def restart(m: Message):
    await m.reply("🔄 <b>Restart ho raha hoon...</b>")
    await asyncio.sleep(1)
    os.execv(sys.executable, [sys.executable, *sys.argv])


# ---------------- bomber engine ----------------

async def fire(chat_id: int, count: int, target: str, custom: str | None, kind: str) -> int:
    global total_sent
    if chat_id in blacklist:
        return 0
    running[chat_id] = True
    sent = 0
    delay = get_delay(chat_id)
    try:
        for _ in range(count):
            while paused.get(chat_id) and running.get(chat_id):
                await asyncio.sleep(0.3)
            if not running.get(chat_id):
                break
            if flag(chat_id, "typing"):
                with suppress(Exception):
                    await bot.send_chat_action(chat_id, ChatAction.TYPING)
            text = make_text(kind, target, custom)
            while True:
                try:
                    await bot.send_message(chat_id, text)
                    sent += 1
                    total_sent += 1
                    break
                except TelegramRetryAfter as e:
                    await asyncio.sleep(e.retry_after + 1)
                    if not running.get(chat_id):
                        break
                except TelegramBadRequest:
                    return sent
            if delay:
                await asyncio.sleep(delay)
    finally:
        running[chat_id] = False
    return sent


async def run_bomb(m: Message, command: CommandObject, kind: str):
    if running.get(m.chat.id):
        return await m.reply("Ek chal raha hai. <code>.cancel</code> karo.")

    if not command.args:
        return await m.reply(
            f"Use: <code>.{kind} 50</code> (reply) ya <code>.{kind} 50 @user</code>"
        )

    count, rest = split_count(command.args, get_limit(m.chat.id))
    if count is None:
        return await m.reply("Count number hona chahiye.")

    target, custom = resolve_bomb_target(m, rest)
    if not target:
        return await m.reply("Target nahi mila.")

    sent = await fire(m.chat.id, count, target, custom, kind)
    if not flag(m.chat.id, "silent"):
        await m.reply(f"✅ <b>{sent}</b>/{count} pel diye. <i>Mode: {get_delay(m.chat.id)}s</i>")


@dp.message(Command("bomb", prefix=P))
@sudo_only
async def bomb(m: Message, command: CommandObject):
    await run_bomb(m, command, "gali")


@dp.message(Command("gali", prefix=P))
@sudo_only
async def gali(m: Message, command: CommandObject):
    await run_bomb(m, command, "gali")


@dp.message(Command("fuck", prefix=P))
@sudo_only
async def fuck(m: Message, command: CommandObject):
    await run_bomb(m, command, "gali")


@dp.message(Command("plain", prefix=P))
@sudo_only
async def plain(m: Message, command: CommandObject):
    await run_bomb(m, command, "plain")


@dp.message(Command("speaker", prefix=P))
@sudo_only
async def speaker(m: Message, command: CommandObject):
    await run_bomb(m, command, "speaker")


@dp.message(Command("shayari", prefix=P))
@sudo_only
async def shayari(m: Message, command: CommandObject):
    await run_bomb(m, command, "shayari")


@dp.message(Command("love", prefix=P))
@sudo_only
async def love(m: Message, command: CommandObject):
    await run_bomb(m, command, "love")


@dp.message(Command("spam", prefix=P))
@sudo_only
async def spam(m: Message, command: CommandObject):
    if running.get(m.chat.id):
        return await m.reply("Ek chal raha hai. <code>.cancel</code> karo.")
    count, rest = split_count(command.args, get_limit(m.chat.id))
    if count is None or not rest:
        return await m.reply("Use: <code>.spam 20 REYVEN papa zindabad</code>")
    target, custom = resolve_bomb_target(m, rest)
    sent = await fire(m.chat.id, count, target, custom, "gali")
    if not flag(m.chat.id, "silent"):
        await m.reply(f"✅ <b>{sent}</b>/{count} spam done.")


# ---------------- raid ----------------

@dp.message(Command("raid", prefix=P))
@sudo_only
async def raid(m: Message, command: CommandObject):
    parts = (command.args or "").split(maxsplit=2)
    if not parts or not parts[0].isdigit():
        return await m.reply("Use: <code>.raid 5 @user</code> ya <code>.raid 5 @user gaali</code>")

    count = clamp(int(parts[0]), 1, 50)
    rest = " ".join(parts[1:]).strip()
    if not rest:
        return await m.reply("Kispe gali? <code>.raid 5 @username</code>")

    target, custom = await resolve_any(m, rest)
    if not target:
        return await m.reply("Target resolve nahi hua. @username ya reply use kar.")

    targets = [c for c in chats if c != m.chat.id and c not in blacklist]
    if not targets:
        return await m.reply("Abhi kisi doosre group me nahi hoon.")

    await m.reply(f"🚀 <b>𝙍𝘼𝙄𝘿</b> — {len(targets)} groups × {count}\nTarget: {target}")

    total = 0
    for cid in targets:
        total += await fire(cid, count, target, custom, "gali")
        await asyncio.sleep(0.8)
        if not any(running.values()):
            break

    await m.reply(f"✅ Raid khatam. <b>{total}</b> messages, {len(targets)} groups.")


# ---------------- catch-all (LAST) ----------------

@dp.message()
async def tracker(m: Message):
    if m.chat.id not in chats and m.chat.type in ("group", "supergroup"):
        chats.add(m.chat.id)
        save_chats()


# ---------------- web ----------------

async def health(request):
    return web.Response(text="ok")


async def start_web():
    app = web.Application()
    app.router.add_get("/", health)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", "8080"))).start()


async def self_ping():
    url = os.getenv("RENDER_EXTERNAL_URL")
    if not url:
        return
    while True:
        await asyncio.sleep(600)
        try:
            async with ClientSession() as s:
                async with s.get(url, timeout=10) as r:
                    await r.text()
        except Exception:
            pass


async def main():
    load_state()
    await start_web()
    asyncio.create_task(self_ping())
    me = await bot.get_me()
    print(
        f"@{me.username} chalu — {len(sudo_users)} sudo, {len(chats)} chats, "
        f"{len(ABUSES_PLAIN) + len(ABUSES_SPEAKER)} gaali, {len(SHAYARI)} shayari, {len(LOVE)} love"
    )
    await dp.start_polling(bot, allowed_updates=["message"])


if __name__ == "__main__":
    asyncio.run(main())
