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
from aiogram.types import ChatPermissions, ErrorEvent, FSInputFile, Message

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
MAX_BOMB = int(os.getenv("MAX_BOMB", "300"))
P = (".", "/")

START_TIME = time.time()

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
    "🦴", "🍌", "🥒", "🍯", "🫧", "🌊", "⚡", "🧨", "💦🥵", "🍆💦",
    "🥵💦", "💀🤣", "🐍💦", "🩲💨", "👅🔥", "🍑💦", "🥴💦", "😩🔥",
    "🤤🍆", "💀💦", "🤢😭", "🪣💦", "🥒💦", "🍌💦",
]

# gali detect karne ke liye keywords
GALI_WORDS = (
    "teri", "tera", "tere", "bkl", "mc", "tmkc", "lode", "laude", "lodu",
    "bhosd", "chut", "maa", "behen", "gaand", "randi", "chutiya", "madarchod",
    "harami", "kutiya", "gandu", "saala", "bhenchod", "lund", "bur", "chodu",
)

# ---------------- fancy fonts ----------------

FONTS = [
    str.maketrans(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘQʀꜱᴛᴜᴠᴡxʏᴢᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘQʀꜱᴛᴜᴠᴡxʏᴢ",
    ),
    str.maketrans(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭",
    ),
    str.maketrans(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ",
    ),
    str.maketrans(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "𝚊𝚋𝚌𝚍𝚎𝚏𝚐𝚑𝚒𝚓𝚔𝚕𝚖𝚗𝚘𝚙𝚚𝚛𝚜𝚝𝚞𝚟𝚠𝚡𝚢𝚣𝙰𝙱𝙲𝙳𝙴𝙵𝙶𝙷𝙸𝙹𝙺𝙻𝙼𝙽𝙾𝙿𝚀𝚁𝚂𝚃𝚄𝚅𝚆𝚇𝚈𝚉",
    ),
    str.maketrans(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "𝓪𝓫𝓬𝓭𝓮𝓯𝓰𝓱𝓲𝓳𝓴𝓵𝓶𝓷𝓸𝓹𝓺𝓻𝓼𝓽𝓾𝓿𝔀𝔁𝔂𝔃𝓐𝓑𝓒𝓓𝓔𝓕𝓖𝓗𝓘𝓙𝓚𝓛𝓜𝓝𝓞𝓟𝓠𝓡𝓢𝓣𝓤𝓥𝓦𝓧𝓨𝓩",
    ),
]


def fancy(body: str) -> str:
    out = []
    for word in body.split(" "):
        core = word.strip(".,!?;:")
        ok = core.isascii() and core.isalpha() and len(core) > 2
        if ok and random.random() < 0.35:
            out.append(word.translate(random.choice(FONTS)))
        else:
            out.append(word)
    return " ".join(out)


# ---------------- deck: 500 gali ----------------

ABUSES = [
    "teri maa ki chut me aaj bhi dum hai bkl 💦🥵",
    "teri maa ki bur ka bhosda khol ke rakh diya mc 🍆💦",
    "teri maa ki chut me pura mohalla ghus jaayega bkl 💦🏘️",
    "teri maa ki bur itni chaudi hai ki truck palat jaaye mc 🚚💦",
    "teri maa ki chut ka paani naas ka ilaaj hai bkl 🧴🤤",
    "teri maa ki bur me keede lag gaye tmkc 🐛💦",
    "teri maa ki chut itni gandi hai ki makkhiyan daaru peeti hain bkl 🪰🍺",
    "teri maa ke bhosde se smell aati hai to padosi bhaag jaate hain mc 🤢💨",
    "teri maa ki bur me kachra daal ke aag laga bkl 🗑️🔥",
    "teri maa ki chut me bazaar khula hai lode 🏪💦",
    "teri maa ke bhosde ka darwaza tuta hua hai tmkc 🚪💦",
    "teri maa ki chut me bhoot rehta hai bkl 👻🍆",
    "teri maa ke bhosde se gajar ka juice nikalti hai mc 🥕🧃",
    "teri maa ki chut ka kuaan sukha hua hai bkl 🪣💦",
    "teri maa ke bhosde me heater chalta hai tmkc 🔥🥵",
    "teri maa ki chut se gud ki khushbu aati hai bkl 🍯🤤",
    "teri maa ki bur me WiFi lagwa diya mc 📶💦",
    "teri maa ke bhosde me metro chala di bkl 🚇🍆",
    "teri maa ki chut pe toll naka lagwa diya tmkc 🚧💦",
    "teri maa ke bhosde me parking board lagwa diya bkl 🅿️🍆",
    "teri maa ki bur me school khol diya mc 🏫💦",
    "teri maa ki chut ka Wikipedia page ban gaya bkl 🌐🍆",
    "teri maa ke bhosde ka drone survey hua tmkc 🛸💦",
    "teri maa ki chut pe OTP aata hai bkl 🔐💦",
    "teri maa ke bhosde ka password bhool gaya mc 🧠💦",
    "teri maa ki bur me login hota hai bkl 👤🍆",
    "teri maa ke bhosde me captcha hai tmkc 🤖💦",
    "teri maa ki chut ka server down ho gaya bkl 🖥️💦",
    "teri maa ke bhosde me lag hai mc 🐌💦",
    "teri maa ki bur ka firewall toot gaya bkl 🧱💦",
    "teri maa ke bhosde me bug hai tmkc 🐛🍆",
    "teri maa ki chut ka update aa gaya bkl ⬆️💦",
    "teri maa ke bhosde me crash ho gaya mc 💥💦",
    "teri maa ki bur me chuna lagaya, deewar gir gayi bkl 🧱💦",
    "teri maa ki chut me diwali mana li tmkc 🪔💦",
    "teri maa ke bhosde me holi kheli bkl 🎨💦",
    "teri maa ki bur me rakhri baandhi mc 🧵💦",
    "teri maa ke bhosde me ganpati sthapit kiya bkl 🐘💦",
    "teri maa ki chut me garba kiya tmkc 💃💦",
    "teri maa ke bhosde me eid manai bkl 🌙💦",
    "teri maa ki bur me christmas tree lagaya mc 🎄💦",
    "teri maa ke bhosde me langar chalu kiya bkl 🍛💦",
    "teri maa ki chut me itni garmi hai ki AC pasina pochta hai tmkc 🥵💦",
    "teri maa ke bhosde me sardi me bhi paseena aata hai bkl 🥶💦",
    "teri maa ki bur me baarish ka paani jama hota hai mc 🌧️💦",
    "teri maa ke bhosde me toofan aata hai bkl 🌪️💦",
    "teri maa ki chut me zameen dhasak gayi tmkc 🕳️💦",
    "teri maa ki bur me jharna hai bkl 🏞️💦",
    "teri maa ke bhosde me barf jami rehti hai mc 🧊💦",
    "teri maa ki chut me volcano hai bkl 🌋💦",
    "teri maa ki bur me bhukamp aata hai tmkc 📉💦",
    "teri maa ki chut mera permanent address hai bkl 🏠💦",
    "teri maa ke bhosde me ration card hai mc 📕💦",
    "teri maa ki chut me aadhar link hai tmkc 🪪💦",
    "teri maa ke bhosde me voter card hai bkl 🗳️💦",
    "teri maa ki bur me mera naqsha hai mc 🗺️💦",
    "teri maa ke bhosde me mera theka hai tmkc 📋💦",
    "teri maa ki chut pe maine paan khaya, peek bhi di bkl 🤎💦",
    "teri maa ke bhosde me gutka daala mc 🌿💦",
    "teri maa ki bur me cigarette bujhayi tmkc 🚬💦",
    "teri maa ke bhosde me daru ki botal rakhi bkl 🍾💦",
    "teri maa ki chut me ganja phoonka mc 🌿💦",
    "teri maa ke bhosde me bhang pila di tmkc 🥛💦",
    "teri maa ki bur me jua khela bkl 🎲💦",
    "teri maa ke bhosde me lottery lagai mc 🎰💦",
    "teri maa ki chut ka signal 5G se tez hai bkl 📡💦",
    "teri maa ki bur ka network full hai tmkc 📶💦",
    "teri maa ke bhosde me roaming chalta hai bkl ✈️💦",
    "teri maa ki chut me data full speed hai mc ⚡💦",
    "teri maa ke bhosde me fiber aaya hai tmkc 🕸️💦",
    "teri maa ki chut me submarine bheji bkl 🚢💦",
    "teri maa ki bur me nauka chalayi mc 🛶💦",
    "teri maa ki chut ka documentary banaya tmkc 🎥💦",
    "teri maa ke bhosde pe book likhi bkl 📚💦",
    "teri maa ki bur ka natak kiya mc 🎭💦",
    "teri maa ke bhosde me gana gaaya tmkc 🎤💦",
    "teri maa ki chut ka poem likha bkl ✍️💦",
    "teri maa ke bhosde ka podcast chalu kiya mc 🎙️💦",
    "teri maa ki bur pe standup kiya tmkc 🎤💦",
    "teri maa ki chut ka meme banaya bkl 🖼️💦",
    "teri maa ke bhosde pe vlog banaya mc 📹💦",
    "teri maa ki bur me AC lagwa diya tmkc ❄️💦",
    "teri maa ke bhosde me pankha lagwa diya bkl 🪭💦",
    "teri maa ki chut me taala daala mc 🔒💦",
    "teri maa ke bhosde me naam ki plate lagwa di tmkc 🪧💦",
    "teri maa ki bur ka vastu karaya bkl 🕉️💦",
    "teri maa ki chut pe kagaz bichha ke soya mc 📰💦",
    "teri maa ke bhosde me pillow rakha tmkc 🛏️💦",
    "teri maa ki bur me razaai daali bkl 🧣💦",
    "teri maa ki chut me mosquito net lagaya mc 🦟💦",
    "teri maa ke bhosde me cooler chala diya tmkc 🌀💦",
    "teri maa ki bur me geyser lagaya bkl 🚿💦",
    "teri maa ke bhosde me chair rakhi mc 🪑💦",
    "teri maa ki chut me light lagwa di tmkc 💡💦",
    "teri maa ke bhosde me farsh lagaya bkl 🧱💦",
    "teri maa ki bur me gubbare bhare mc 🎈💦",
    "teri maa ko autowale ke paas bithake chhoda tmkc 🛺💦",
    "teri maa ko ATM me choda bkl 🏧💦",
    "teri maa ko Google pe daala mc 🔍💦",
    "teri maa ki bur ka YouTube channel bana diya tmkc 📺💦",
    "teri maa ke bhosde me gaushala khol di bkl 🐄💦",
    "teri maa ki chut me namak daal diya mc 🧂💦",
    "teri maa ke bhosde me mirchi daali tmkc 🌶️💦",
    "teri maa ki chut me haldi lagayi bkl 🟡💦",
    "teri maa ke bhosde me tel daala mc 🛢️💦",
    "teri maa ki bur me atta gunda tmkc 🌾💦",
    "teri maa ke bhosde me biryani pakayi bkl 🍛💦",
    "teri maa ki chut me samosa talwaya mc 🥟💦",
    "teri maa ke bhosde me jalebi bana di tmkc 🍥💦",
    "teri maa ki bur me kulfi jamai bkl 🍦💦",
    "teri maa ke bhosde me paan ki dukaan kholi mc 🍃💦",
    "teri maa ki chut me ganne ka juice nikala tmkc 🎋💦",
    "teri maa ke bhosde me nariyal phoda bkl 🥥💦",
    "teri maa ki bur me aam ke ped lagaye mc 🥭💦",
    "teri maa ke bhosde me tarbooj ugaya tmkc 🍉💦",
    "teri maa ki chut me pyaaz kata bkl 🧅💦",
    "teri maa ke bhosde me chai patti daali mc 🫖💦",
    "teri maa ki bur me doodh dala tmkc 🥛💦",
    "teri maa ke bhosde me dhaniya daala bkl 🌿💦",
    "teri maa ki chut me laung lagaya mc 🌰💦",
    "teri maa ke bhosde me elaichi daali tmkc 🫘💦",
    "teri maa ki bur me kesar daali bkl 🌸💦",
    "teri maa ke bhosde me kaju daala mc 🥜💦",
    "teri maa ki chut me pista daala tmkc 🥜💦",
    "teri maa ki bur me thandai ki botal rakhi bkl 🍶💦",
    "teri maa ke bhosde me jhaadu maar ke safai ki mc 🧹💦",
    "teri maa ki chut me kamra kirae pe chadha diya tmkc 🏠💦",
    "teri maa ki bur me mitti daal ke paudha ugaya bkl 🌱💦",
    "teri maa ke bhosde me doob ke mar jaa mc 🏊💦",
    "teri maa ki chut me hi bistar laga tmkc 🛏️💦",
    "teri maa ke bhosde me hi naha le bkl 🚿💦",
    "teri maa ki bur me kapde dhole mc 🧺💦",
    "teri maa ki chut me hi padhai kar tmkc 📚💦",
    "teri maa ke bhosde me hi mar ja bkl ⚰️💦",
    "teri maa ki bur me itna paani hai ki mohalla nahaa le mc 🚿💦",
    "teri maa ki chut me aisa swaad hai ki jeebh chipak jaaye tmkc 👅💦",
    "teri maa ke bhosde me aisa nasha hai ki chakkar aa jaaye bkl 🌀💦",
    "teri maa ki bur itni gehri hai ki aawaz goonjti hai mc 🕳️💦",
    "teri maa ke bhosde me pura din bita ke aaya tmkc 🕛💦",
    "teri maa ki chut pe tera pura khandaan rehta hai bkl 🏘️💦",
    "teri maa ki bur me tera baap bhi ghusa tha, tu nikla mc 👶💦",
    "teri maa ki chut se tu nikla, wapas doob ja tmkc 🌊💦",
    "teri maa ke bhosde me teri behen ka bhi naqsha hai bkl 🗺️💦",
    "teri maa ki bur me teri nani ka address hai mc 👵💦",
    "teri maa ki chut ka bhosda khandani hai tmkc 🏚️💦",
    "teri maa ki bur me teen peedhi se chudai ho rahi hai bkl 💀💦",
    "teri maa ki chut me tera khandaan doob gaya mc 🫧💦",
    "teri maa ke bhosde ka board lagwa de tmkc 🪧💦",
    "teri maa ki bur ka darwaza khol ke rakh bkl 🚪💦",
    "teri maa ki chut me se aawaz aati hai mc 🔊💦",
    "teri maa ke bhosde me ghoom-ghoom ke aaya tmkc 🌙💦",
    "teri maa ki bur me torch leke gaya bkl 🔦💦",
    "teri maa ki chut me khoye hue ko dhoondh liya mc 🧭💦",
    "teri maa ke bhosde ka naksha banaya tmkc 🗺️💦",
    "teri maa ki bur me pura ghar basa diya bkl 🏡💦",
    "teri maa ki chut me bachche khelne aate hain mc 🧒💦",
    "teri maa ke bhosde me school ka bell bajta hai tmkc 🔔💦",
    "teri maa ki bur me coaching chalti hai bkl 📚💦",
    "teri maa ki chut ka syllabus bada hai mc 📖💦",
    "teri maa ke bhosde ka exam hard hai tmkc ✍️💦",
    "teri maa ki bur me copy chhut gayi bkl 📝💦",
    "teri maa ki chut me pencil ghum gayi mc ✏️💦",
    "teri maa ke bhosde me rubber se mitaya tmkc 🧽💦",
    "teri maa ki bur me scale se naapa bkl 📏💦",
    "teri maa ki chut me geometry box gira mc 📐💦",
    "teri maa ke bhosde me calculator fail ho gaya tmkc 🧮💦",
    "teri maa ki bur ka result aaya bkl 📊💦",
    "teri maa ki chut me grace marks mile mc 🎯💦",
    "teri maa ke bhosde me re-exam hai tmkc 🔁💦",
    "teri maa ki bur me practical chalta hai bkl 🧪💦",
    "teri maa ki chut me viva hota hai mc 🗣️💦",
    "teri maa ke bhosde me submission pending hai tmkc 📄💦",
    "teri maa ki bur me attendance kam hai bkl 📉💦",
    "teri maa ki chut me fine lag gaya mc 💸💦",
    "teri maa ke bhosde me TC mil gayi tmkc 🎓💦",
    "teri maa ki bur ka admission ho gaya bkl 🏫💦",
    "teri maa ki chut me scholarship mili mc 🪙💦",
    "teri maa ke bhosde me hostel hai tmkc 🛏️💦",
    "teri maa ki bur me mess chalta hai bkl 🍽️💦",
    "teri maa ki chut me ragging hui mc 🥊💦",
    "teri maa ke bhosde me placement lagi tmkc 💼💦",
    "teri maa ki bur me package mila bkl 💰💦",
    "teri maa ki chut me joining letter aaya mc 📩💦",
    "teri maa ke bhosde me ID card bana tmkc 🪪💦",
    "teri maa ki bur me cabin hai bkl 🪑💦",
    "teri maa ki chut me meeting chalti hai mc 📅💦",
    "teri maa ke bhosde me target diya tmkc 🎯💦",
    "teri maa ki bur me appraisal hua bkl 📈💦",
    "teri maa ki chut me promotion mili mc 🏆💦",
    "teri maa ke bhosde me increment ruka tmkc ⏳💦",
    "teri maa ki bur me PIP lagi bkl 📉💦",
    "teri maa ki chut me notice period hai mc 📆💦",
    "teri maa ke bhosde me resignation di tmkc 📄💦",
    "teri maa ki bur me FnF hua bkl 💵💦",
    "teri maa ki chut me experience letter mila mc 📜💦",
    "teri maa ke bhosde me reference diya tmkc 🤝💦",
    "teri maa ki bur me naukri badli bkl 🔄💦",
    "teri maa ki chut me sarkari kaam hai mc 🏛️💦",
    "teri maa ke bhosde me file lagi tmkc 🗂️💦",
    "teri maa ki bur me babu baitha hai bkl 🧑‍💼💦",
    "teri maa ki chut me rishwat chalti hai mc 💵💦",
    "teri maa ke bhosde me stamp lagaya tmkc 🖊️💦",
    "teri maa ki bur me challan kata bkl 🧾💦",
    "teri maa ki chut me court chalti hai mc ⚖️💦",
    "teri maa ke bhosde me vakil khada hai tmkc 👨‍⚖️💦",
    "teri maa ki bur me case darj hua bkl 📋💦",
    "teri maa ki chut me tareekh padi mc 📅💦",
    "teri maa ke bhosde me peshi hai tmkc 🚶💦",
    "teri maa ki bur me zamaanat mili bkl 💰💦",
    "teri maa ki chut me jail bhi hai mc 🔒💦",
    "teri maa ke bhosde me havayat hai tmkc 🚔💦",
    "teri maa ki bur me thana hai bkl 🏤💦",
    "teri maa ki chut me SI baitha hai mc 👮💦",
    "teri maa ke bhosde me challan bhar diya tmkc 🧾💦",
    "teri maa ki bur me court date aayi bkl 📅💦",
    "teri maa ki chut me appeal chali mc 📢💦",
    "teri maa ke bhosde me stay mila tmkc ✋💦",
    "teri maa ki bur me order aaya bkl 📜💦",
    "teri maa ki chut me review file hui mc 🗃️💦",
    "teri maa ke bhosde me judge bhi aaya tmkc 👨‍⚖️💦",
    "teri maa ki bur me faisla sunaya bkl 🔨💦",
    "teri maa ki chut me tarikh badhi mc 📆💦",
    "teri maa ke bhosde me haziri lag gayi tmkc ✍️💦",
    "teri maa ki bur me fees bhari bkl 💵💦",
    "teri maa ki chut me affidavit bana mc 📄💦",
    "teri maa ke bhosde me notary lagaya tmkc 🖊️💦",
    "teri maa ki bur me witness khada hai bkl 🧍💦",
    "teri maa ki chut me cross hua mc ❌💦",
    "teri maa ke bhosde me argument chala tmkc 🗣️💦",
    "teri maa ki bur me bahas hui bkl 🔥💦",
    "teri maa ki chut me hartaal chali mc ✊💦",
    "teri maa ke bhosde me dharna hai tmkc 🪧💦",
    "teri maa ki bur me police lathi chali bkl 🪵💦",
    "teri maa ki chut me aansu gir gaye mc 😭💦",
    "teri maa ke bhosde me bhid lagi tmkc 👥💦",
    "teri maa ki bur me bhaag-daud hui bkl 🏃💦",
    "teri maa ki chut me bachav hua mc 🛡️💦",
    "teri maa ke bhosde me rescue chala tmkc 🚑💦",
    "teri maa ki bur me hospital bheja bkl 🏥💦",
    "teri maa ki chut me plaster chadha mc 🩹💦",
    "teri maa ke bhosde me injection laga tmkc 💉💦",
    "teri maa ki bur me dawai chali bkl 💊💦",
    "teri maa ki chut me ward bana mc 🛏️💦",
    "teri maa ke bhosde me oxygen laga tmkc 🫁💦",
    "teri maa ki bur me stretcher aaya bkl 🛌💦",
    "teri maa ki chut me operation hua mc 🔪💦",
    "teri maa ke bhosde me stitches lage tmkc 🪡💦",
    "teri maa ki bur me bandage hua bkl 🩹💦",
    "teri maa ki chut me discharge mila mc 🚪💦",
    "teri maa ke bhosde me bill aaya tmkc 🧾💦",
    "teri maa ki bur me insurance fail hua bkl 📉💦",
    "teri maa ki chut me cash chahiye mc 💵💦",
    "teri maa ke bhosde me loan lena pada tmkc 🏦💦",
    "teri maa ki bur me EMI chalu hai bkl 📆💦",
    "teri maa ki chut me byaj chadha mc 📈💦",
    "teri maa ke bhosde me guarantee di tmkc 🤝💦",
    "teri maa ki bur me zamaanat bhaari padi bkl ⚖️💦",
    "teri maa ki chut me pakka hua mc ✅💦",
    "teri maa ke bhosde me mukadma chala tmkc 📋💦",
    "teri maa ki bur me judgment aaya bkl 🔨💦",
    "teri maa ki chut me sunwai hui mc 🗣️💦",
    "teri maa ke bhosde me date padi tmkc 📅💦",
    "teri maa ki bur me adjourn hua bkl ⏭️💦",
    "teri maa ki chut me cost laga mc 💸💦",
    "teri maa ke bhosde me seal hui tmkc 🔏💦",
    "teri maa ki bur me kanfisket hua bkl 📦💦",
    "teri maa ki chut me nilami hui mc 🔨💦",
    "teri maa ke bhosde me bid lagi tmkc 💰💦",
    "teri maa ki bur me registry hui bkl 📜💦",
    "teri maa ki chut me stamp duty bhari mc 🖊️💦",
    "teri maa ke bhosde me mutation hua tmkc 📄💦",
    "teri maa ki bur me naksha pass hua bkl 🗺️💦",
    "teri maa ki chut me plot kata mc 📐💦",
    "teri maa ke bhosde me boundary bani tmkc 🧱💦",
    "teri maa ki bur me deewar uthi bkl 🧱💦",
    "teri maa ki chut me gate laga mc 🚪💦",
    "teri maa ke bhosde me lock laga tmkc 🔐💦",
    "teri maa ki bur me guard baitha bkl 💂💦",
    "teri maa ki chut me kutta bhaunkta hai mc 🐕💦",
    "teri maa ke bhosde me billee ghoomti hai tmkc 🐈💦",
    "teri maa ki bur me bandar koodta hai bkl 🐒💦",
    "teri maa ki chut me suar rehta hai mc 🐖💦",
    "teri maa ke bhosde me bakri chugti hai tmkc 🐐💦",
    "teri maa ki bur me murgi ande deti hai bkl 🐔💦",
    "teri maa ki chut me gaay baithi hai mc 🐄💦",
    "teri maa ke bhosde me bhains ghusi tmkc 🐃💦",
    "teri maa ki bur me ghoda hihinaata hai bkl 🐎💦",
    "teri maa ki chut me haathi ghusa mc 🐘💦",
    "teri maa ke bhosde me oont baitha tmkc 🐪💦",
    "teri maa ki bur me sher dahaadta hai bkl 🦁💦",
    "teri maa ki chut me saanp lota mc 🐍💦",
    "teri maa ke bhosde me magarmach baitha tmkc 🐊💦",
    "teri maa ki bur me machhli tairi bkl 🐟💦",
    "teri maa ki chut me kekda chala mc 🦀💦",
    "teri maa ke bhosde me kachhua ghusa tmkc 🐢💦",
    "teri maa ki bur me mendak kooda bkl 🐸💦",
    "teri maa ki chut me chipkali chali mc 🦎💦",
    "teri maa ke bhosde me makdi jaala bunti hai tmkc 🕷️💦",
    "teri maa ki bur me madhumakhi chhatti hai bkl 🐝💦",
    "teri maa ki chut me titli udti hai mc 🦋💦",
    "teri maa ke bhosde me chooha daudta hai tmkc 🐀💦",
    "teri maa ki bur me khargosh kooda bkl 🐇💦",
    "teri maa ki chut me mor nachta hai mc 🦚💦",
    "teri maa ke bhosde me tota bolta hai tmkc 🦜💦",
    "teri maa ki bur me kauwa baithe bkl 🐦‍⬛💦",
    "teri maa ki chut me kabootar ghoorta hai mc 🕊️💦",
    "teri maa ke bhosde me murga baang deta hai tmkc 🐓💦",
    "teri maa ki bur me bataakh karti hai bkl 🦆💦",
    "teri maa ki chut me hans udta hai mc 🦢💦",
    "teri maa ke bhosde me ullu baithta hai tmkc 🦉💦",
    "teri maa ki bur me chidiya chahchati hai bkl 🐤💦",
    "teri maa ki chut me giddh mandraata hai mc 🦅💦",
    "teri maa ke bhosde me koyal kookti hai tmkc 🐦💦",
    "teri maa ki bur me bagula khada hai bkl 🦩💦",
    "teri maa ki chut me panchhi ghar banate hain mc 🪹💦",
    "teri maa ke bhosde me ande rakhe hain tmkc 🥚💦",
    "teri maa ki bur me chooza nikla bkl 🐣💦",
    "teri maa ki chut me pankh gire hain mc 🪶💦",
    "teri maa ke bhosde me ghonsla hai tmkc 🪺💦",
    "teri maa ki bur me dana chugta hai bkl 🌾💦",
    "teri maa ki chut me paani bhara hai mc 🫧💦",
    "teri maa ke bhosde me kai chalti hai tmkc 🐠💦",
    "teri maa ki bur me moti mile hain bkl 🦪💦",
    "teri maa ki chut me jaal phasa hai mc 🕸️💦",
    "teri maa ke bhosde me lehar aati hai tmkc 🌊💦",
    "teri maa ki bur me jahaaz doobta hai bkl 🚢💦",
    "teri maa ki chut me harbour hai mc ⚓💦",
    "teri maa ke bhosde me light house hai tmkc 🗼💦",
    "teri maa ki bur me machhuara jaal daalta hai bkl 🎣💦",
    "teri maa ki chut me naav tairti hai mc 🛶💦",
    "teri maa ke bhosde me tufan me ghaseet ta hai tmkc 🌪️💦",
    "teri maa ki bur me kinara nahi milta bkl 🧭💦",
    "teri maa ki chut me gehrai hai mc 🕳️💦",
    "teri maa ke bhosde me doob ke mar jaa tmkc 🏊💦",
    "teri maa ki bur me oxygen khatam hota hai bkl 🫁💦",
    "teri maa ki chut me pressure badhta hai mc 📈💦",
    "teri maa ke bhosde me kaanp uthta hai tmkc 🥶💦",
    "teri maa ki bur me raat bit jaati hai bkl 🌙💦",
    "teri maa ki chut me subah hoti hai mc 🌅💦",
    "teri maa ke bhosde me dhoop aati hai tmkc ☀️💦",
    "teri maa ki bur me chhaanv hai bkl 🌥️💦",
    "teri maa ki chut me baadal mandraate hain mc ☁️💦",
    "teri maa ke bhosde me bijli kadakti hai tmkc ⚡💦",
    "teri maa ki bur me megh garajta hai bkl 🌩️💦",
    "teri maa ki chut me ole padte hain mc 🧊💦",
    "teri maa ke bhosde me dhund hai tmkc 🌫️💦",
    "teri maa ki bur me kohra chhata hai bkl 🌁💦",
    "teri maa ki chut me thandi hawa chalti hai mc 🌬️💦",
    "teri maa ke bhosde me garmi tarapti hai tmkc 🥵💦",
    "teri maa ki bur me loo chalti hai bkl 🔥💦",
    "teri maa ki chut me mausam badalta hai mc 🌦️💦",
    "teri maa ke bhosde me mitti udti hai tmkc 🌪️💦",
    "teri maa ki bur me dhundhla dhundhla hai bkl 🌫️💦",
    "teri maa ki chut me safed dhuen hai mc 💨💦",
    "teri maa ke bhosde me raakh hai tmkc 🪶💦",
    "teri maa ki bur me chingari udti hai bkl ✨💦",
    "teri maa ki chut me aag bhadakti hai mc 🔥💦",
    "teri maa ke bhosde me patthar pigalte hain tmkc 🪨💦",
    "teri maa ki bur me loha garam hota hai bkl ⚙️💦",
    "teri maa ki chut me koi aa ke sekta hai mc 🔥💦",
    "teri maa ke bhosde me roti banti hai tmkc 🫓💦",
    "teri maa ki bur me handi chadhti hai bkl 🍲💦",
    "teri maa ki chut me khichdi pakti hai mc 🍚💦",
    "teri maa ke bhosde me daal ubal rahi hai tmkc 🥘💦",
    "teri maa ki bur me sabzi kat rahi hai bkl 🔪💦",
    "teri maa ki chut me masala pis raha hai mc 🧂💦",
    "teri maa ke bhosde me chakki chalti hai tmkc ⚙️💦",
    "teri maa ki bur me sil-batta hai bkl 🪨💦",
    "teri maa ki chut me ugal raha hai mc 🫧💦",
    "teri maa ke bhosde me jhaag bhar gaya tmkc 🫧💦",
    "teri maa ki bur me se bhaap nikalti hai bkl 💨💦",
    "teri maa ki chut me dhuan bhara hai mc 🌫️💦",
    "teri maa ke bhosde me chaawal gire hain tmkc 🌾💦",
    "teri maa ki bur me chana bheege hain bkl 🫘💦",
    "teri maa ki chut me matar phoot rahe hain mc 🫛💦",
    "teri maa ke bhosde me aloo sad rahe hain tmkc 🥔💦",
    "teri maa ki bur me gobhi phooli hai bkl 🥦💦",
    "teri maa ki chut me kheera rakh diya mc 🥒💦",
    "teri maa ke bhosde me kela ghusa tmkc 🍌💦",
    "teri maa ki bur me baingan latka hai bkl 🍆💦",
    "teri maa ki chut me kaddu baitha hai mc 🎃💦",
    "teri maa ke bhosde me tori latki hai tmkc 🥒💦",
    "teri maa ki bur me karela kadwa hai bkl 🥒💦",
    "teri maa ki chut me mirchi teekhi hai mc 🌶️💦",
    "teri maa ke bhosde me nimbu nichoda tmkc 🍋💦",
    "teri maa ki bur me aam meetha hai bkl 🥭💦",
    "teri maa ki chut me seb lal hai mc 🍎💦",
    "teri maa ke bhosde me angur latke hain tmkc 🍇💦",
    "teri maa ki bur me anaar khula hai bkl 🍎💦",
    "teri maa ki chut me kela paka hai mc 🍌💦",
    "teri maa ke bhosde me santra nichoda tmkc 🍊💦",
    "teri maa ki bur me papita hai bkl 🍈💦",
    "teri maa ki chut me khajoor hai mc 🌴💦",
    "teri maa ke bhosde me akhrot gire hain tmkc 🥜💦",
    "teri maa ki bur me badaam hai bkl 🌰💦",
    "teri maa ki chut me makhana hai mc 🍿💦",
    "teri maa ke bhosde me gud daala tmkc 🍯💦",
    "teri maa ki bur me shahad hai bkl 🍯💦",
    "teri maa ki chut me dudh ka katora rakha mc 🥛💦",
    "teri maa ke bhosde me dahi jama tmkc 🥣💦",
    "teri maa ki bur me makkhan hai bkl 🧈💦",
    "teri maa ki chut me paneer hai mc 🧀💦",
    "teri maa ke bhosde me chai patti daali tmkc 🫖💦",
    "teri maa ki bur me coffee hai bkl ☕💦",
    "teri maa ki chut me shikanji hai mc 🥤💦",
    "teri maa ke bhosde me lassi hai tmkc 🥛💦",
    "teri maa ki bur me sattu hai bkl 🥣💦",
    "teri maa ki chut me poha hai mc 🍚💦",
    "teri maa ke bhosde me upma hai tmkc 🍲💦",
    "teri maa ki bur me idli hai bkl 🍥💦",
    "teri maa ki chut me dosa sekta hai mc 🥞💦",
    "teri maa ke bhosde me sambhar girta hai tmkc 🥣💦",
    "teri maa ki bur me chutney hai bkl 🥫💦",
    "teri maa ki chut me vada hai mc 🍩💦",
    "teri maa ke bhosde me puri talti hai tmkc 🫓💦",
    "teri maa ki bur me kachori hai bkl 🥟💦",
    "teri maa ki chut me pakora hai mc 🍤💦",
    "teri maa ke bhosde me bhajiya hai tmkc 🥘💦",
    "teri maa ki bur me halwa hai bkl 🍮💦",
    "teri maa ki chut me kheer hai mc 🍚💦",
    "teri maa ke bhosde me rasgulla hai tmkc 🍡💦",
    "teri maa ki bur me gulab jamun hai bkl 🍮💦",
    "teri maa ki chut me barfi hai mc 🍬💦",
    "teri maa ke bhosde me peda hai tmkc 🍥💦",
    "teri maa ki bur me soan papdi hai bkl 🍬💦",
    "teri maa ki chut me laddoo hain mc 🟡💦",
    "teri maa ke bhosde me imarti hai tmkc 🍩💦",
    "teri maa ki bur me malpua hai bkl 🥞💦",
    "teri maa ki chut me rabri hai mc 🍮💦",
    "teri maa ke bhosde me phirni hai tmkc 🍚💦",
    "teri maa ki bur me gajar ka halwa hai bkl 🥕💦",
    "teri maa ki chut me moong dal hai mc 🫘💦",
    "teri maa ke bhosde me chhole hain tmkc 🫘💦",
    "teri maa ki bur me rajma ubal raha hai bkl 🫘💦",
    "teri maa ki chut me kadi chadhi hai mc 🍲💦",
    "teri maa ke bhosde me saag pak raha hai tmkc 🥬💦",
    "teri maa ki bur me makki ki roti hai bkl 🌽💦",
    "teri maa ki chut me bajre ka khana hai mc 🌾💦",
    "teri maa ke bhosde me jowar hai tmkc 🌾💦",
    "teri maa ki bur me sarson khili hai bkl 🌼💦",
    "teri maa ki chut me haldi ugi hai mc 🟡💦",
    "teri maa ke bhosde me adrak hai tmkc 🫚💦",
    "teri maa ki bur me lehsun hai bkl 🧄💦",
    "teri maa ki chut me kothimbir hai mc 🌿💦",
    "teri maa ke bhosde me pudina hai tmkc 🌿💦",
    "teri maa ki bur me curry patta hai bkl 🍃💦",
    "teri maa ki chut me tez patta hai mc 🍂💦",
    "teri maa ke bhosde me dalchini hai tmkc 🪵💦",
    "teri maa ki bur me jaiphal hai bkl 🌰💦",
    "teri maa ki chut me chakra phool hai mc ⭐💦",
    "teri maa ke bhosde me saunf hai tmkc 🌿💦",
    "teri maa ki bur me jeera hai bkl 🫘💦",
    "teri maa ki chut me methi dana hai mc 🌱💦",
    "teri maa ke bhosde me rai chhidki tmkc 🌾💦",
    "teri maa ki bur me hing hai bkl 🧂💦",
    "teri maa ki chut me amchur hai mc 🥭💦",
    "teri maa ke bhosde me achar hai tmkc 🫙💦",
    "teri maa ki bur me murabba hai bkl 🍯💦",
    "teri maa ki chut me chutney pisi hai mc 🥫💦",
    "teri maa ke bhosde me papad sekta hai tmkc 🫓💦",
    "teri maa ki bur me badi hai bkl 🥟💦",
    "teri maa ki chut me chaat banti hai mc 🥗💦",
    "teri maa ke bhosde me golgappa hai tmkc 🫧💦",
    "teri maa ki bur me tikki talti hai bkl 🍔💦",
    "teri maa ki chut me chowmein hai mc 🍜💦",
    "teri maa ke bhosde me momos hain tmkc 🥟💦",
    "teri maa ki bur me roll banta hai bkl 🌯💦",
    "teri maa ki chut me pizza hai mc 🍕💦",
    "teri maa ke bhosde me burger hai tmkc 🍔💦",
    "teri maa ki bur me fries hain bkl 🍟💦",
    "teri maa ki chut me pasta hai mc 🍝💦",
    "teri maa ke bhosde me sandwich hai tmkc 🥪💦",
    "teri maa ki bur me cake hai bkl 🎂💦",
    "teri maa ki chut me pastry hai mc 🧁💦",
    "teri maa ke bhosde me ice cream hai tmkc 🍦💦",
    "teri maa ki bur me chocolate hai bkl 🍫💦",
    "teri maa ki chut me toffee hai mc 🍬💦",
    "teri maa ke bhosde me chips hain tmkc 🥔💦",
    "teri maa ki bur me popcorn hai bkl 🍿💦",
    "teri maa ki chut me cola hai mc 🥤💦",
    "teri maa ke bhosde me soda hai tmkc 🫧💦",
    "teri maa ki bur me beer hai bkl 🍺💦",
    "teri maa ki chut me whisky hai mc 🥃💦",
    "teri maa ke bhosde me desi daru hai tmkc 🍶💦",
    "teri maa ki bur me tharra hai bkl 🍾💦",
    "teri maa ki chut me nasha chadha hai mc 🌀💦",
    "teri maa ke bhosde me hangover hai tmkc 😵💦",
    "teri maa ki bur me chakkar hai bkl 💫💦",
    "teri maa ki chut me ulti aati hai mc 🤢💦",
    "teri maa ke bhosde me sir dukhta hai tmkc 🤕💦",
    "teri maa ki bur me bukhaar hai bkl 🌡️💦",
    "teri maa ki chut me khansi hai mc 🤧💦",
    "teri maa ke bhosde me sardi hai tmkc 🥶💦",
    "teri maa ki bur me zukaam hai bkl 🤒💦",
    "teri maa ki chut me gala kharab hai mc 🗣️💦",
    "teri maa ke bhosde me dard hai tmkc 😖💦",
    "teri maa ki bur me sujan hai bkl 🫧💦",
    "teri maa ki chut me kharish hai mc ✋💦",
    "teri maa ke bhosde me jalan hai tmkc 🔥💦",
    "teri maa ki bur me chhale hain bkl 🩹💦",
    "teri maa ki chut me nishaan hai mc ✍️💦",
    "teri maa ke bhosde me til hai tmkc ⚫💦",
    "teri maa ki bur me daag hai bkl 🟤💦",
    "teri maa ki chut me jhaaiyan hain mc ➖💦",
    "teri maa ke bhosde me baal ug aaye tmkc 🪶💦",
    "teri maa ki bur me safed baal hain bkl 🤍💦",
    "teri maa ki chut me gudgudi hoti hai mc 🪶💦",
    "teri maa ke bhosde me khujli hoti hai tmkc ✋💦",
    "teri maa ki bur me koi cheez chubhti hai bkl 📌💦",
    "teri maa ki chut me koi rehta hai mc 🧍💦",
    "teri maa ke bhosde me aawaz goonjti hai tmkc 🔊💦",
    "teri maa ki bur me seeti bajti hai bkl 🎶💦",
    "teri maa ki chut me ghanti bajti hai mc 🔔💦",
    "teri maa ke bhosde me dholak bajta hai tmkc 🥁💦",
    "teri maa ki bur me shehnai chalti hai bkl 🎺💦",
    "teri maa ki chut me harmonium hai mc 🎹💦",
    "teri maa ke bhosde me tabla hai tmkc 🪘💦",
    "teri maa ki bur me guitar hai bkl 🎸💦",
    "teri maa ki chut me flute hai mc 🪈💦",
    "teri maa ke bhosde me sarangi hai tmkc 🎻💦",
    "teri maa ki bur me manjira hai bkl 🪘💦",
    "teri maa ki chut me nagada bajta hai mc 🥁💦",
    "teri maa ke bhosde me DJ chalta hai tmkc 🎧💦",
    "teri maa ki bur me party hai bkl 🎉💦",
    "teri maa ki chut me disco hai mc 🪩💦",
    "teri maa ke bhosde me light jhalti hai tmkc 💡💦",
    "teri maa ki bur me rang-birangi roshni hai bkl 🌈💦",
    "teri maa ki chut me sitare hain mc ⭐💦",
    "teri maa ke bhosde me chaand hai tmkc 🌙💦",
    "teri maa ki bur me suraj hai bkl ☀️💦",
    "teri maa ki chut me aakash hai mc 🌌💦",
    "teri maa ke bhosde me duniya basi hai tmkc 🌍💦",
    "teri maa ki bur me galaxy hai bkl 🌠💦",
    "teri maa ki chut me kaala chhed hai mc 🕳️💦",
    "teri maa ke bhosde me antriksh hai tmkc 🚀💦",
    "teri maa ki bur me udaan hoti hai bkl 🛸💦",
    "teri maa ki chut me gravity fail hai mc 🌍💦",
    "teri maa ke bhosde me chand par utar aaya tmkc 🌕💦",
    "teri maa ki bur me mausam bana hai bkl 🌤️💦",
    "teri maa ki chut me hawai jahaaz udta hai mc ✈️💦",
    "teri maa ke bhosde me airport hai tmkc 🛫💦",
    "teri maa ki bur me runway hai bkl 🛬💦",
    "teri maa ki chut me boarding pass hai mc 🎫💦",
    "teri maa ke bhosde me check-in hota hai tmkc 🧳💦",
    "teri maa ki bur me luggage hai bkl 🧳💦",
    "teri maa ki chut me security check hai mc 🛂💦",
    "teri maa ke bhosde me immigration hai tmkc 🛃💦",
    "teri maa ki bur me visa laga hai bkl 📘💦",
    "teri maa ki chut me stamp hai mc 🖊️💦",
    "teri maa ke bhosde me duty free hai tmkc 🛍️💦",
    "teri maa ki bur me terminal hai bkl 🏢💦",
    "teri maa ki chut me departure hai mc 🛫💦",
    "teri maa ke bhosde me arrival hai tmkc 🛬💦",
    "teri maa ki bur me delay hai bkl ⏳💦",
    "teri maa ki chut me cancellation hai mc ❌💦",
    "teri maa ke bhosde me refund hai tmkc 💵💦",
    "teri maa ki bur me boarding karwa di bkl 🎫💦",
    "teri maa ki chut me take off hua mc 🛫💦",
    "teri maa ke bhosde me landing hui tmkc 🛬💦",
    "teri maa ki bur me turbulence hai bkl 🌪️💦",
    "teri maa ki chut me seat belt bandh mc 🪢💦",
    "teri maa ke bhosde me oxygen mask gir gaya tmkc 🫁💦",
    "teri maa ki bur me emergency exit hai bkl 🚪💦",
    "teri maa ki chut me pilot baitha hai mc 👨‍✈️💦",
    "teri maa ke bhosde me cabin crew hai tmkc 👩‍✈️💦",
    "teri maa ki bur me trolley chalti hai bkl 🛒💦",
    "teri maa ki chut me cart hai mc 🛒💦",
    "teri maa ke bhosde me belt chalti hai tmkc ⚙️💦",
    "teri maa ki bur me scanner hai bkl 📡💦",
    "teri maa ki chut me metal detector bajta hai mc 🔔💦",
    "teri maa ke bhosde me frisking hui tmkc ✋💦",
    "teri maa ki bur me stamping hui bkl 🖊️💦",
    "teri maa ki chut me gate number laga mc 🚪💦",
    "teri maa ke bhosde me lounge hai tmkc 🛋️💦",
    "teri maa ki bur me coffee shop hai bkl ☕💦",
    "teri maa ki chut me khada hai mc 🧍💦",
    "teri maa ke bhosde me queue lagi tmkc 👥💦",
    "teri maa ki bur me announcement hoti hai bkl 📢💦",
    "teri maa ki chut me final call hai mc 📣💦",
    "teri maa ke bhosde me boarding closed ho gayi tmkc 🚫💦",
    "teri maa ki bur me no show hai bkl 🙈💦",
    "teri maa ki chut me waitlist hai mc 📝💦",
    "teri maa ke bhosde me RAC hai tmkc 🎫💦",
    "teri maa ki bur me berth hai bkl 🛏️💦",
    "teri maa ki chut me side lower hai mc 🛌💦",
    "teri maa ke bhosde me upper berth hai tmkc 🪜💦",
    "teri maa ki bur me chain lagao bkl ⛓️💦",
    "teri maa ki chut me TTE aaya mc 🧑‍✈️💦",
    "teri maa ke bhosde me ticket check hua tmkc 🎫💦",
    "teri maa ki bur me bina ticket chadha bkl 🚫💦",
    "teri maa ki chut me fine laga mc 💸💦",
    "teri maa ke bhosde me pantry hai tmkc 🍽️💦",
    "teri maa ki bur me khana milta hai bkl 🍱💦",
    "teri maa ki chut me chai milti hai mc ☕💦",
    "teri maa ke bhosde me katori gir gayi tmkc 🥣💦",
    "teri maa ki bur me paani tapakta hai bkl 💧💦",
    "teri maa ki chut me gandagi hai mc 🗑️💦",
    "teri maa ke bhosde me jhaadu chalta hai tmkc 🧹💦",
    "teri maa ki bur me safai hui bkl 🧼💦",
    "teri maa ki chut me phenyl daala mc 🧴💦",
    "teri maa ke bhosde me harpic daala tmkc 🚽💦",
    "teri maa ki bur me odonil hai bkl 🌸💦",
    "teri maa ki chut me hit spray chidka mc 🪰💦",
    "teri maa ke bhosde me rat poison rakha tmkc 🐀💦",
    "teri maa ki bur me lakshman rekha khinch di bkl ➖💦",
    "teri maa ki chut me darwaza band kiya mc 🚪💦",
    "teri maa ke bhosde me kundi lagayi tmkc 🔒💦",
    "teri maa ki bur me zanzir daali bkl ⛓️💦",
    "teri maa ki chut me pehra baitha diya mc 💂💦",
    "teri maa ke bhosde me CCTV lagaya tmkc 📹💦",
    "teri maa ki bur me alarm laga bkl 🚨💦",
    "teri maa ki chut me siren bajti hai mc 📢💦",
    "teri maa ke bhosde me toli aati hai tmkc 👥💦",
    "teri maa ki bur me bheed lagi bkl 🧍💦",
    "teri maa ki chut me dhakka-mukki hai mc 🤼💦",
    "teri maa ke bhosde me laathi chali tmkc 🪵💦",
    "teri maa ki bur me aansu baha bkl 😭💦",
    "teri maa ki chut me cheekh nikli mc 😱💦",
    "teri maa ke bhosde me chilla-chilli hui tmkc 📣💦",
    "teri maa ki bur me kalesh hua bkl 🥊💦",
    "teri maa ki chut me jhagda chala mc 🗣️💦",
    "teri maa ke bhosde me sulah hui tmkc 🤝💦",
    "teri maa ki bur me compromise hua bkl ⚖️💦",
    "teri maa ki chut me samjhauta hua mc 📝💦",
    "teri maa ke bhosde me haath milaya tmkc 🤝💦",
    "teri maa ki bur me gale lage bkl 🫂💦",
    "teri maa ki chut me pappi hui mc 💋💦",
    "teri maa ke bhosde me pyar hua tmkc ❤️💦",
    "teri maa ki bur me shaadi hui bkl 💍💦",
    "teri maa ki chut me baraat aayi mc 🐎💦",
    "teri maa ke bhosde me dhol baja tmkc 🥁💦",
    "teri maa ki bur me nach hua bkl 💃💦",
    "teri maa ki chut me khana khila mc 🍛💦",
    "teri maa ke bhosde me vidaai hui tmkc 🚗💦",
    "teri maa ki bur me rona hua bkl 😭💦",
    "teri maa ki chut me sindoor bhara mc 🟥💦",
    "teri maa ke bhosde me mangalsutra laga tmkc 📿💦",
    "teri maa ki bur me saat phere hue bkl 🔥💦",
    "teri maa ki chut me kanyadaan hua mc 🙏💦",
    "teri maa ke bhosde me jaymala padi tmkc 💐💦",
    "teri maa ki bur me mehndi lagi bkl 🌿💦",
    "teri maa ki chut me sangeet hua mc 🎼💦",
    "teri maa ke bhosde me haldi lagi tmkc 🟡💦",
    "teri maa ki bur me baraat laut gayi bkl 🚶💦",
    "teri maa ki chut me tera baap roya mc 😭💦",
    "teri maa ke bhosde me tera baap ghutno pe aaya tmkc 🧎💦",
    "teri maa ki bur me tera baap ki aukaat dikhi bkl 💀💦",
    "teri maa ki chut me tera baap ka kamar tuta mc 🦴💦",
    "teri maa ke bhosde me tera baap ghisat gaya tmkc 🧹💦",
    "teri maa ki bur me tera baap ka paseena baha bkl 💧💦",
    "teri maa ki chut me tera baap ki saans phooli mc 🫁💦",
    "teri maa ke bhosde me tera baap dher ho gaya tmkc 🪨💦",
    "teri maa ki bur me tera baap ne haath jod liye bkl 🙏💦",
    "teri maa ki chut me tera baap ka ghar chhut gaya mc 🏚️💦",
    "teri maa ke bhosde me tera baap ka paisa ud gaya tmkc 💸💦",
    "teri maa ki bur me tera baap ka chain gaya bkl ⛓️💦",
    "teri maa ki chut me tera baap ka mobile gira mc 📱💦",
    "teri maa ke bhosde me tera baap ki chappal chhut gayi tmkc 🩴💦",
    "teri maa ki bur me tera baap ka chashma tuta bkl 👓💦",
    "teri maa ki chut me tera baap ka kurta phata mc 👕💦",
    "teri maa ke bhosde me tera baap ka dhoti dhila hua tmkc 🩳💦",
    "teri maa ki bur me tera baap ki topi ud gayi bkl 🧢💦",
    "teri maa ki chut me tera baap nanga ho gaya mc 🩲💦",
    "teri maa ke bhosde me tera baap sharma gaya tmkc 😳💦",
    "teri maa ki bur me tera baap ka muh utar gaya bkl 😞💦",
    "teri maa ki chut me tera baap ka dil tuta mc 💔💦",
    "teri maa ke bhosde me tera baap ro-ro ke soya tmkc 😴💦",
    "teri maa ki bur me tera baap ka sapna tuta bkl 💤💦",
    "teri maa ki chut me tera baap ka bhojan chhut gaya mc 🍽️💦",
    "teri maa ke bhosde me tera baap ki neend chali gayi tmkc 🌙💦",
    "teri maa ki bur me tera baap ki sehat bigdi bkl 🩺💦",
    "teri maa ki chut me tera baap hospital pahuncha mc 🏥💦",
    "teri maa ke bhosde me tera baap ki dawai chali tmkc 💊💦",
    "teri maa ki bur me tera baap ka injection laga bkl 💉💦",
    "teri maa ki chut me tera baap ka plaster hua mc 🩹💦",
    "teri maa ke bhosde me tera baap ki tijori khali hui tmkc 🪙💦",
    "teri maa ki bur me tera baap ne karza liya bkl 🏦💦",
    "teri maa ki chut me tera baap ne byaj bhara mc 📈💦",
    "teri maa ke bhosde me tera baap ki gaadi bik gayi tmkc 🚗💦",
    "teri maa ki bur me tera baap ne zameen bechi bkl 🏞️💦",
    "teri maa ki chut me tera baap ki dukaan band hui mc 🏪💦",
    "teri maa ke bhosde me tera baap ka thela uth gaya tmkc 🛒💦",
    "teri maa ki bur me tera baap ki izzat gayi bkl 🎩💦",
    "teri maa ki chut me tera baap ka naam badnaam hua mc 📢💦",
    "teri maa ke bhosde me tera baap ko log hasne lage tmkc 🤣💦",
    "teri maa ki bur me tera baap galiyon me ghumta hai bkl 🚶💦",
    "teri maa ki chut me tera baap ka sir jhuk gaya mc 🙇💦",
    "teri maa ke bhosde me tera baap ki umar badh gayi tmkc 👴💦",
    "teri maa ki bur me tera baap ka baal safed hua bkl 🤍💦",
    "teri maa ki chut me tera baap ka kamar dard hai mc 🦴💦",
    "teri maa ke bhosde me tera baap ko chashma chahiye tmkc 👓💦",
    "teri maa ki bur me tera baap ko danda chahiye bkl 🪵💦",
    "teri maa ki chut me tera baap ko sahara chahiye mc 🦯💦",
    "teri maa ke bhosde me tera baap ab bachcha hai tmkc 👶💦",
    "teri maa ki bur me tera baap ka doodh chhut gaya bkl 🥛💦",
    "teri maa ki chut me tera baap ka munh maila hua mc 🤢💦",
    "teri maa ke bhosde me tera baap ka kapda maila hua tmkc 👕💦",
    "teri maa ki bur me tera baap ka joota ghisa bkl 👞💦",
    "teri maa ki chut me tera baap ki chappal tut gayi mc 🩴💦",
    "teri maa ke bhosde me tera baap ka bistar chhut gaya tmkc 🛏️💦",
    "teri maa ki bur me tera baap ki chhatar ud gayi bkl ☂️💦",
    "teri maa ki chut me tera baap ka ghar tuta mc 🏚️💦",
    "teri maa ke bhosde me tera baap ka kuan sookha tmkc 🪣💦",
    "teri maa ki bur me tera baap ki bijli kat gayi bkl 💡💦",
    "teri maa ki chut me tera baap ka meter ud gaya mc ⚙️💦",
    "teri maa ke bhosde me tera baap ka bill bhara tmkc 🧾💦",
    "teri maa ki bur me tera baap ka connection kat gaya bkl 🔌💦",
    "teri maa ki chut me tera baap ka ration kat gaya mc 🍚💦",
    "teri maa ke bhosde me tera baap ka naam kat gaya tmkc 📋💦",
    "teri maa ki bur me tera baap ka card band hua bkl 💳💦",
    "teri maa ki chut me tera baap ka khaata khali hua mc 🏦💦",
    "teri maa ke bhosde me tera baap ka cheque bounce hua tmkc 🧾💦",
    "teri maa ki bur me tera baap ka loan default hua bkl 📉💦",
    "teri maa ki chut me tera baap ka CIBIL bigda mc 📊💦",
    "teri maa ke bhosde me tera baap ka guarantor bhaaga tmkc 🏃💦",
    "teri maa ki bur me tera baap ko court bulaya bkl ⚖️💦",
    "teri maa ki chut me tera baap ka case chala mc 📋💦",
    "teri maa ke bhosde me tera baap ka vakil fail hua tmkc 👨‍⚖️💦",
    "teri maa ki bur me tera baap ka faisla hua bkl 🔨💦",
    "teri maa ki chut me tera baap ka jurmana laga mc 💸💦",
    "teri maa ke bhosde me tera baap ko saza mili tmkc ⛓️💦",
    "teri maa ki bur me tera baap jail gaya bkl 🔒💦",
    "teri maa ki chut me tera baap chhut gaya mc 🚪💦",
    "teri maa ke bhosde me tera baap ka hawala hua tmkc 🧾💦",
    "teri maa ki bur me tera baap ka zamana badal gaya bkl 🔄💦",
    "teri maa ki chut me tera baap ka waqt kharab chala mc ⏳💦",
    "teri maa ke bhosde me tera baap ka sitara doob gaya tmkc 🌠💦",
    "teri maa ki bur me tera baap ka naseeb phat gaya bkl 🎲💦",
    "teri maa ki chut me tera baap ka kismat chali mc 🥀💦",
    "teri maa ke bhosde me tera baap ka din bigda tmkc 📅💦",
    "teri maa ki bur me tera baap ka subah kharab hui bkl 🌅💦",
    "teri maa ki chut me tera baap ka chai gir gaya mc ☕💦",
    "teri maa ke bhosde me tera baap ka tiffin chhut gaya tmkc 🍱💦",
    "teri maa ki bur me tera baap ka bus chhut gayi bkl 🚌💦",
    "teri maa ki chut me tera baap ka auto chhut gaya mc 🛺💦",
    "teri maa ke bhosde me tera baap ka train chhut gaya tmkc 🚂💦",
    "teri maa ki bur me tera baap ka flight chhut gaya bkl ✈️💦",
    "teri maa ki chut me tera baap ka interview bigda mc 🧑‍💼💦",
    "teri maa ke bhosde me tera baap ka exam fail hua tmkc 📄💦",
    "teri maa ki bur me tera baap ka form rad hua bkl 🗂️💦",
    "teri maa ki chut me tera baap ka naam cut gaya mc ❌💦",
    "teri maa ke bhosde me tera baap ka chance nikal gaya tmkc ⏰💦",
    "teri maa ki bur me tera baap ka mauka chala gaya bkl 🚪💦",
    "teri maa ki chut me tera baap ka roj banta hai mc 🔁💦",
    "teri maa ke bhosde me tera baap ka roz pitta hai tmkc 🥊💦",
    "teri maa ki bur me tera baap ka roz phatta hai bkl 💥💦",
    "teri maa ki chut me tera baap ka roz rona hota hai mc 😭💦",
    "teri maa ke bhosde me tera baap ka roz jhukna padta hai tmkc 🙇💦",
    "teri maa ki bur me tera baap ka roz joota padta hai bkl 👞💦",
    "teri maa ki chut me tera baap ka roz thappad padta hai mc 🖐️💦",
    "teri maa ke bhosde me tera baap ka roz apmaan hota hai tmkc 😞💦",
    "teri maa ki bur me tera baap ka roz mazaak banta hai bkl 🤡💦",
    "teri maa ki chut me tera baap ka roz tamasha hota hai mc 🎪💦",
    "teri maa ke bhosde me tera baap ka roz circus chalta hai tmkc 🎠💦",
    "teri maa ki bur me tera baap ka roz mela lagta hai bkl 🎡💦",
    "teri maa ki chut me tera baap ka roz naach hota hai mc 💃💦",
    "teri maa ke bhosde me tera baap ka roz baja bajta hai tmkc 🥁💦",
    "teri maa ki bur me tera baap ka roz dholak bajti hai bkl 🪘💦",
    "teri maa ki chut me tera baap ka roz bhandara hota hai mc 🍛💦",
    "teri maa ke bhosde me tera baap ka roz prasad baant ta hai tmkc 🍬💦",
    "teri maa ki bur me tera baap ka roz pooja hoti hai bkl 🪔💦",
    "teri maa ki chut me tera baap ka roz aarti hoti hai mc 🔔💦",
    "teri maa ke bhosde me tera baap ka roz ghanti bajti hai tmkc 🛕💦",
    "teri maa ki bur me tera baap ka roz murti sthapit hoti hai bkl 🗿💦",
    "teri maa ki chut me tera baap ka roz ganga snan hota hai mc 🏞️💦",
    "teri maa ke bhosde me tera baap ka roz teerth hota hai tmkc 🚩💦",
    "teri maa ki bur me tera baap ka roz yatra hoti hai bkl 🧳💦",
    "teri maa ki chut me tera baap ka roz darshan hota hai mc 👁️💦",
    "teri maa ke bhosde me tera baap ka roz chadhava chadhta hai tmkc 🌺💦",
    "teri maa ki bur me tera baap ka roz nariyal phootta hai bkl 🥥💦",
    "teri maa ki chut me tera baap ka roz agarbatti jalti hai mc 🕯️💦",
    "teri maa ke bhosde me tera baap ka roz dhoop jalti hai tmkc 🌫️💦",
    "teri maa ki bur me tera baap ka roz kapoor jalta hai bkl 🔥💦",
    "teri maa ki chut me tera baap ka roz tilak hota hai mc 🟥💦",
    "teri maa ke bhosde me tera baap ka roz aashirwad milta hai tmkc 🙏💦",
    "teri maa ki bur me tera baap ka roz dua milti hai bkl 🤲💦",
    "teri maa ki chut me tera baap ka roz fateha hoti hai mc 📖💦",
    "teri maa ke bhosde me tera baap ka roz namaz padhi jaati hai tmkc 🕌💦",
    "teri maa ki bur me tera baap ka roz roza khulta hai bkl 🌙💦",
    "teri maa ki chut me tera baap ka roz iftar hota hai mc 🍇💦",
    "teri maa ke bhosde me tera baap ka roz sehri hoti hai tmkc 🌄💦",
    "teri maa ki bur me tera baap ka roz azaan goonjti hai bkl 📢💦",
    "teri maa ki chut me tera baap ka roz topi pehni jaati hai mc 🧢💦",
    "teri maa ke bhosde me tera baap ka roz tasbeeh ghoomti hai tmkc 📿💦",
    "teri maa ki bur me tera baap ka roz jannat ka darwaza khulta hai bkl 🚪💦",
    "teri maa ki chut me tera baap ka roz dozakh dikhta hai mc 🔥💦",
    "teri maa ke bhosde me tera baap ka roz hisaab hota hai tmkc 📊💦",
    "teri maa ki bur me tera baap ka roz mizan tulta hai bkl ⚖️💦",
    "teri maa ki chut me tera baap ka roz paseena tapakta hai mc 💧💦",
    "teri maa ke bhosde me tera baap ka roz ghisat-ta hai tmkc 🧎💦",
    "teri maa ki bur me tera baap ka roz dum ghutta hai bkl 🫁💦",
    "teri maa ki chut me tera baap ka roz takleef hoti hai mc 😖💦",
    "teri maa ke bhosde me tera baap ka roz dard hota hai tmkc 🩹💦",
    "teri maa ki bur me tera baap ka roz mitti milti hai bkl 🪨💦",
    "teri maa ki chut me tera baap ka roz dhool udti hai mc 🌫️💦",
    "teri maa ke bhosde me tera baap ka roz kachra banta hai tmkc 🗑️💦",
    "teri maa ki bur me tera baap ka roz kida banta hai bkl 🐛💦",
    "teri maa ki chut me tera baap ka roz makhkhi banti hai mc 🪰💦",
    "teri maa ke bhosde me tera baap ka roz machhar banta hai tmkc 🦟💦",
    "teri maa ki bur me tera baap ka roz jhaadi ugti hai bkl 🌿💦",
    "teri maa ki chut me tera baap ka roz kanta lagta hai mc 🌵💦",
    "teri maa ke bhosde me tera baap ka roz phool khilta hai tmkc 🌻💦",
    "teri maa ki bur me tera baap ka roz bagiya banti hai bkl 🌳💦",
    "teri maa ki chut me tera baap ka roz jangal hota hai mc 🌲💦",
    "teri maa ke bhosde me tera baap ka roz pahad hota hai tmkc ⛰️💦",
    "teri maa ki bur me tera baap ka roz nadi bahti hai bkl 🏞️💦",
    "teri maa ki chut me tera baap ka roz samundar uthta hai mc 🌊💦",
    "teri maa ke bhosde me tera baap ka roz toofan aata hai tmkc 🌪️💦",
    "teri maa ki bur me tera baap ka roz kaand hota hai bkl 💥💦",
    "teri maa ki chut me tera baap ka roz hungama hai mc 📢💦",
    "teri maa ke bhosde me tera baap ka roz kila khulta hai tmkc 🏰💦",
    "teri maa ki bur me tera baap ka roz khazana milta hai bkl 💎💦",
    "teri maa ki chut me tera baap ka roz sona nikalta hai mc 🥇💦",
    "teri maa ke bhosde me tera baap ka roz heera chmaka hai tmkc 💠💦",
    "teri maa ki bur me tera baap ka roz moti girta hai bkl 🫧💦",
    "teri maa ki chut me tera baap ka roz panna hai mc 💚💦",
    "teri maa ke bhosde me tera baap ka roz laal hai tmkc 🟥💦",
    "teri maa ki bur me tera baap ka roz neelam hai bkl 🟦💦",
    "teri maa ki chut me tera baap ka roz po khada hai mc 📿💦",
    "teri maa ke bhosde me tera baap ka roz taj hai tmkc 👑💦",
    "teri maa ki bur me tera baap ka roz takht hai bkl 🪑💦",
    "teri maa ki chut me tera baap ka roz darbar lagta hai mc 🏛️💦",
    "teri maa ke bhosde me tera baap ka roz salaam hota hai tmkc 🙇💦",
    "teri maa ki bur me tera baap ka roz khitaab milta hai bkl 🎖️💦",
    "teri maa ki chut me tera baap ka roz inaam milta hai mc 🏆💦",
    "teri maa ke bhosde me tera baap ka roz medal milta hai tmkc 🥇💦",
    "teri maa ki bur me tera baap ka roz certificate banta hai bkl 📜💦",
    "teri maa ki chut me tera baap ka roz photo chhapti hai mc 📰💦",
    "teri maa ke bhosde me tera baap ka roz interview hota hai tmkc 🎙️💦",
    "teri maa ki bur me tera baap ka roz news banti hai bkl 📺💦",
    "teri maa ki chut me tera baap ka roz viral hota hai mc 📈💦",
    "teri maa ke bhosde me tera baap ka roz trend chalta hai tmkc 🔥💦",
    "teri maa ki bur me tera baap ka roz meme banta hai bkl 🖼️💦",
    "teri maa ki chut me tera baap ka roz status lagta hai mc 💬💦",
    "teri maa ke bhosde me tera baap ka roz story aati hai tmkc 📱💦",
    "teri maa ki bur me tera baap ka roz reel banti hai bkl 🎬💦",
    "teri maa ki chut me tera baap ka roz short chadhta hai mc 📲💦",
    "teri maa ke bhosde me tera baap ka roz like milta hai tmkc 👍💦",
    "teri maa ki bur me tera baap ka roz comment aata hai bkl 💬💦",
    "teri maa ki chut me tera baap ka roz share hota hai mc 🔁💦",
    "teri maa ke bhosde me tera baap ka roz tag lagta hai tmkc 🔔💦",
    "teri maa ki bur me tera baap ka roz notification aata hai bkl 📩💦",
    "teri maa ki chut me tera baap ka roz follow badhta hai mc ➕💦",
    "teri maa ke bhosde me tera baap ka roz unfollow hota hai tmkc ➖💦",
    "teri maa ki bur me tera baap ka roz block lagta hai bkl 🚫💦",
    "teri maa ki chut me tera baap ka roz report hota hai mc 🚩💦",
    "teri maa ke bhosde me tera baap ka roz ban lagta hai tmkc ⛔💦",
    "teri maa ki bur me tera baap ka roz appeal jaati hai bkl 📤💦",
    "teri maa ki chut me tera baap ka roz unban milta hai mc ✅💦",
    "teri maa ke bhosde me tera baap ka roz password badalta hai tmkc 🔑💦",
    "teri maa ki bur me tera baap ka roz logout hota hai bkl 🚪💦",
    "teri maa ki chut me tera baap ka roz login hota hai mc 👤💦",
    "teri maa ke bhosde me tera baap ka roz OTP aata hai tmkc 🔐💦",
    "teri maa ki bur me tera baap ka roz captcha aata hai bkl 🤖💦",
    "teri maa ki chut me tera baap ka roz error aata hai mc ⚠️💦",
    "teri maa ke bhosde me tera baap ka roz crash hota hai tmkc 💥💦",
    "teri maa ki bur me tera baap ka roz update aata hai bkl ⬆️💦",
    "teri maa ki chut me tera baap ka roz patch lagta hai mc 🩹💦",
    "teri maa ke bhosde me tera baap ka roz bug milta hai tmkc 🐛💦",
    "teri maa ki bur me tera baap ka roz fix hota hai bkl 🔧💦",
    "teri maa ki chut me tera baap ka roz rebuild hota hai mc 🏗️💦",
    "teri maa ke bhosde me tera baap ka roz deploy hota hai tmkc 🚀💦",
    "teri maa ki bur me tera baap ka roz server girta hai bkl 🖥️💦",
    "teri maa ki chut me tera baap ka roz backup banta hai mc 💾💦",
    "teri maa ke bhosde me tera baap ka roz restore hota hai tmkc ♻️💦",
    "teri maa ki bur me tera baap ka roz migrate hota hai bkl 🔄💦",
    "teri maa ki chut me tera baap ka roz scale hota hai mc 📈💦",
    "teri maa ke bhosde me tera baap ka roz load badhta hai tmkc 📊💦",
    "teri maa ki bur me tera baap ka roz timeout hota hai bkl ⏳💦",
    "teri maa ki chut me tera baap ka roz retry chalta hai mc 🔁💦",
    "teri maa ke bhosde me tera baap ka roz queue lagti hai tmkc 📋💦",
    "teri maa ki bur me tera baap ka roz worker marta hai bkl ⚙️💦",
    "teri maa ki chut me tera baap ka roz job fail hoti hai mc ❌💦",
    "teri maa ke bhosde me tera baap ka roz cron chalta hai tmkc ⏰💦",
    "teri maa ki bur me tera baap ka roz log likha jaata hai bkl 📝💦",
    "teri maa ki chut me tera baap ka roz alert aata hai mc 🚨💦",
    "teri maa ke bhosde me tera baap ka roz monitor hota hai tmkc 📡💦",
    "teri maa ki bur me tera baap ka roz dashboard khulta hai bkl 📊💦",
    "teri maa ki chut me tera baap ka roz graph girta hai mc 📉💦",
    "teri maa ke bhosde me tera baap ka roz bill badhta hai tmkc 🧾💦",
    "teri maa ki bur me tera baap ka roz kharcha hota hai bkl 💸💦",
    "teri maa ki chut me tera baap ka roz budget fail hota hai mc 📉💦",
    "teri maa ke bhosde me tera baap ka roz plan dhahata hai tmkc 🧱💦",
    "teri maa ki bur me tera baap ka roz sapna tootta hai bkl 💔💦",
    "teri maa ki chut me tera baap ka roz bharosa tootta hai mc 🫂💦",
    "teri maa ke bhosde me tera baap ka roz umeed marti hai tmkc 🕯️💦",
    "teri maa ki bur me tera baap ka roz himmat girta hai bkl 🪂💦",
    "teri maa ki chut me tera baap ka roz hausla chhut-ta hai mc 🧗💦",
    "teri maa ke bhosde me tera baap ka roz dum nikalta hai tmkc 🫁💦",
    "teri maa ki bur me tera baap ka roz jaan jaati hai bkl 💀💦",
    "teri maa ki chut me tera baap ka roz maut aati hai mc ⚰️💦",
    "teri maa ke bhosde me tera baap ka roz kabar khudti hai tmkc 🪦💦",
    "teri maa ki bur me tera baap ka roz shraadh hota hai bkl 🪔💦",
    "teri maa ki chut me tera baap ka roz pind daan hota hai mc 🍚💦",
    "teri maa ke bhosde me tera baap ka roz moksh milta hai tmkc 🕉️💦",
    "teri maa ki bur me tera baap ka roz janam hota hai bkl 👶💦",
    "teri maa ki chut me tera baap ka roz bachcha banta hai mc 🧒💦",
    "teri maa ke bhosde me tera baap ka roz budha hota hai tmkc 👴💦",
    "teri maa ki bur me tera baap ka roz chakkar pura hota hai bkl 🔄💦",
    "teri maa ki chut me tera baap ka roz cycle ghoomti hai mc ♻️💦",
    "teri maa ke bhosde me tera baap ka roz chakka chalta hai tmkc 🎡💦",
    "teri maa ki bur me tera baap ka roz ghoomta rehta hai bkl 🌀💦",
    "teri maa ki chut me tera baap ka roz bhatakta hai mc 🧭💦",
    "teri maa ke bhosde me tera baap ka roz kho jaata hai tmkc 🗺️💦",
    "teri maa ki bur me tera baap ka roz rasta bhoolta hai bkl 🚶💦",
    "teri maa ki chut me tera baap ka roz ghar nahi pahunchta mc 🏠💦",
    "teri maa ke bhosde me tera baap ka roz darwaza band milta hai tmkc 🚪💦",
    "teri maa ki bur me tera baap ka roz taala lagta hai bkl 🔒💦",
    "teri maa ki chut me tera baap ka roz khada reh jaata hai mc 🧍💦",
    "teri maa ke bhosde me tera baap ka roz laut-ta hai tmkc ↩️💦",
    "teri maa ki bur me tera baap ka roz wapas aata hai bkl 🔁💦",
    "teri maa ki chut me tera baap ka roz haar jaata hai mc 🏳️💦",
    "teri maa ke bhosde me tera baap ka roz maat khata hai tmkc 📉💦",
    "teri maa ki bur me tera baap ka roz pichhada hai bkl 🥈💦",
    "teri maa ki chut me tera baap ka roz doosra hai mc 🥈💦",
    "teri maa ke bhosde me tera baap ka roz teesra hai tmkc 🥉💦",
    "teri maa ki bur me tera baap ka roz last aata hai bkl 🏁💦",
    "teri maa ki chut me tera baap ka roz disqualify hota hai mc 🚫💦",
    "teri maa ke bhosde me tera baap ka roz out hota hai tmkc ⚾💦",
    "teri maa ki bur me tera baap ka roz bowled hota hai bkl 🏏💦",
    "teri maa ki chut me tera baap ka roz LBW hota hai mc 🦵💦",
    "teri maa ke bhosde me tera baap ka roz run out hota hai tmkc 🏃💦",
    "teri maa ki bur me tera baap ka roz stumped hota hai bkl 🧤💦",
    "teri maa ki chut me tera baap ka roz caught hota hai mc 🤲💦",
    "teri maa ke bhosde me tera baap ka roz clean bold hota hai tmkc 💥💦",
    "teri maa ki bur me tera baap ka roz hat-trick hoti hai bkl 🎩💦",
    "teri maa ki chut me tera baap ka roz six padta hai mc 6️⃣💦",
    "teri maa ke bhosde me tera baap ka roz chauka padta hai tmkc 4️⃣💦",
    "teri maa ki bur me tera baap ka roz dot ball hoti hai bkl ⚫💦",
    "teri maa ki chut me tera baap ka roz wide hoti hai mc ↔️💦",
    "teri maa ke bhosde me tera baap ka roz no ball hoti hai tmkc ⭕💦",
    "teri maa ki bur me tera baap ka roz over pura hota hai bkl 🔚💦",
    "teri maa ki chut me tera baap ka roz innings khatam hoti hai mc 🏏💦",
    "teri maa ke bhosde me tera baap ka roz match harta hai tmkc 📉💦",
    "teri maa ki bur me tera baap ka roz series harti hai bkl 🏆💦",
    "teri maa ki chut me tera baap ka roz trophy chhut-ti hai mc 🏅💦",
    "teri maa ke bhosde me tera baap ka roz award chhut-ta hai tmkc 🎖️💦",
    "teri maa ki bur me tera baap ka roz record banta hai bkl 📈💦",
    "teri maa ki chut me tera baap ka roz century hoti hai mc 💯💦",
    "teri maa ke bhosde me tera baap ka roz double century hoti hai tmkc 💯💦",
    "teri maa ki bur me tera baap ka roz batting karti hai bkl 🏏💦",
    "teri maa ki chut me tera baap ka roz fielding karta hai mc 🧤💦",
    "teri maa ke bhosde me tera baap ka roz wicketkeeping karta hai tmkc 🧤💦",
    "teri maa ki bur me tera baap ka roz umpire banta hai bkl 🧑‍⚖️💦",
    "teri maa ki chut me tera baap ka roz commentary karta hai mc 🎙️💦",
    "teri maa ke bhosde me tera baap ka roz scorecard bharta hai tmkc 📋💦",
    "teri maa ki bur me tera baap ka roz DRS leta hai bkl 📺💦",
    "teri maa ki chut me tera baap ka roz review fail hota hai mc ❌💦",
    "teri maa ke bhosde me tera baap ka roz third umpire dekhta hai tmkc 👁️💦",
    "teri maa ki bur me tera baap ka roz slow over rate hoti hai bkl ⏱️💦",
    "teri maa ki chut me tera baap ka roz penalty lagti hai mc 💸💦",
    "teri maa ke bhosde me tera baap ka roz fine lagta hai tmkc 🧾💦",
    "teri maa ki bur me tera baap ka roz ban lagta hai bkl ⛔💦",
    "teri maa ki chut me tera baap ka roz match ban hota hai mc 🚫💦",
    "teri maa ke bhosde me tera baap ka roz doping me pakda jaata hai tmkc 💉💦",
    "teri maa ki bur me tera baap ka roz test hota hai bkl 🧪💦",
    "teri maa ki chut me tera baap ka roz sample jaata hai mc 🧫💦",
    "teri maa ke bhosde me tera baap ka roz report aati hai tmkc 📄💦",
    "teri maa ki bur me tera baap ka roz result aata hai bkl 📊💦",
    "teri maa ki chut me tera baap ka roz positive nikalta hai mc ➕💦",
    "teri maa ke bhosde me tera baap ka roz negative nikalta hai tmkc ➖💦",
    "teri maa ki bur me tera baap ka roz medical fail hota hai bkl 🩺💦",
    "teri maa ki chut me tera baap ka roz fitness girta hai mc 📉💦",
    "teri maa ke bhosde me tera baap ka roz wazan badhta hai tmkc ⚖️💦",
    "teri maa ki bur me tera baap ka roz pet nikalta hai bkl 🫃💦",
    "teri maa ki chut me tera baap ka roz kamar dukhta hai mc 🦴💦",
    "teri maa ke bhosde me tera baap ka roz ghutna chatak-ta hai tmkc 🦵💦",
    "teri maa ki bur me tera baap ka roz takla hota hai bkl 👨‍🦲💦",
    "teri maa ki chut me tera baap ka roz daant girta hai mc 🦷💦",
    "teri maa ke bhosde me tera baap ka roz chashma lagta hai tmkc 👓💦",
    "teri maa ki bur me tera baap ka roz hearing aid lagta hai bkl 🦻💦",
    "teri maa ki chut me tera baap ka roz danda lagta hai mc 🪵💦",
    "teri maa ke bhosde me tera baap ka roz wheelchair aati hai tmkc ♿💦",
    "teri maa ki bur me tera baap ka roz stretcher aata hai bkl 🛌💦",
    "teri maa ki chut me tera baap ka roz oxygen lagta hai mc 🫁💦",
    "teri maa ke bhosde me tera baap ka roz saline chadhta hai tmkc 💧💦",
    "teri maa ki bur me tera baap ka roz ICU hota hai bkl 🏥💦",
    "teri maa ki chut me tera baap ka roz ventilator lagta hai mc 🫁💦",
    "teri maa ke bhosde me tera baap ka roz monitor bajta hai tmkc 📟💦",
    "teri maa ki bur me tera baap ka roz flat line aati hai bkl ➖💦",
    "teri maa ki chut me tera baap ka roz dhadkan rukti hai mc ❤️💦",
    "teri maa ke bhosde me tera baap ka roz maut hoti hai tmkc 💀💦",
    "teri maa ki bur me tera baap ka roz antim sanskar hota hai bkl 🪔💦",
    "teri maa ki chut me tera baap ka roz arthi nikalti hai mc ⚰️💦",
    "teri maa ke bhosde me tera baap ka roz ram naam satya hai tmkc 🙏💦",
    "teri maa ki bur me tera baap ka roz tera rona hota hai bkl 😭💦",
    "teri maa ki chut me tera baap ka roz teri maa hasi hai mc 🤣💦",
    "teri maa ke bhosde me tera baap ka roz panda baithta hai bkl 🧑‍🦲💦",
    "teri maa ki bur me tera baap ka roz pind chadhta hai mc 🍚💦",
    "teri maa ki chut me tera baap ka roz terahvi hoti hai mc 🪔💦",
    "teri maa ke bhosde me tera baap ka roz barsi aati hai tmkc 📅💦",
    "teri maa ki bur me tera baap ka roz shraadh padta hai bkl 🌾💦",
    "teri maa ki chut me tera baap ka roz kuan bharta hai mc 🪣💦",
    "teri maa ke bhosde me tera baap ka roz ped lagta hai tmkc 🌳💦",
    "teri maa ki bur me tera baap ka roz pathar rakha jaata hai bkl 🪨💦",
    "teri maa ki chut me tera baap ka roz diya jalta hai mc 🪔💦",
    "teri maa ke bhosde me tera baap ka roz phool chadhte hain tmkc 🌼💦",
    "teri maa ki bur me tera baap ka roz paani chadhta hai bkl 💧💦",
    "teri maa ki chut me tera baap ka roz doodh chadhta hai mc 🥛💦",
    "teri maa ke bhosde me tera baap ka roz tilak hota hai tmkc 🟥💦",
    "teri maa ki bur me tera baap ka roz aarti hoti hai bkl 🔔💦",
    "teri maa ki chut me tera baap ka roz bhajan hota hai mc 🎶💦",
    "teri maa ke bhosde me tera baap ka roz kirtan hota hai tmkc 🪘💦",
    "teri maa ki bur me tera baap ka roz prasad milta hai bkl 🍬💦",
    "teri maa ki chut me tera baap ka roz aashirwad milta hai mc 🙏💦",
    "teri maa ke bhosde me tera baap ka roz tera naam liya jaata hai tmkc 🗣️💦",
    "teri maa ki bur me tera baap ka roz teri maa rota hai bkl 😭💦",
    "teri maa ki chut me tera baap ka roz teri maa chudti hai mc 💦💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chhodta hai tmkc 🚶💦",
    "teri maa ki bur me tera baap ka roz teri maa ko yaad karta hai bkl 💭💦",
    "teri maa ki chut me tera baap ka roz teri maa ke paas aata hai mc 🛏️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa se milta hai tmkc 🤝💦",
    "teri maa ki bur me tera baap ka roz teri maa ko dekhta hai bkl 👀💦",
    "teri maa ki chut me tera baap ka roz teri maa hansti hai mc 😊💦",
    "teri maa ke bhosde me tera baap ka roz teri maa nachti hai tmkc 💃💦",
    "teri maa ki bur me tera baap ka roz teri maa gaati hai bkl 🎤💦",
    "teri maa ki chut me tera baap ka roz teri maa pakaati hai mc 🍳💦",
    "teri maa ke bhosde me tera baap ka roz teri maa jhaadu karti hai tmkc 🧹💦",
    "teri maa ki bur me tera baap ka roz teri maa kapde dhoti hai bkl 🧺💦",
    "teri maa ki chut me tera baap ka roz teri maa bartan dhoti hai mc 🍽️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa paani laati hai tmkc 🪣💦",
    "teri maa ki bur me tera baap ka roz teri maa khana deti hai bkl 🍛💦",
    "teri maa ki chut me tera baap ka roz teri maa chai deti hai mc ☕💦",
    "teri maa ke bhosde me tera baap ka roz teri maa bistar lagati hai tmkc 🛏️💦",
    "teri maa ki bur me tera baap ka roz teri maa chaadar deti hai bkl 🧣💦",
    "teri maa ki chut me tera baap ka roz teri maa takiya deti hai mc 🛏️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa pair dabati hai tmkc 🦶💦",
    "teri maa ki bur me tera baap ka roz teri maa sir sehti hai bkl 🤕💦",
    "teri maa ki chut me tera baap ka roz teri maa galti karti hai mc ❌💦",
    "teri maa ke bhosde me tera baap ka roz teri maa maafi maangti hai tmkc 🙏💦",
    "teri maa ki bur me tera baap ka roz teri maa ro-ro ke manati hai bkl 😭💦",
    "teri maa ki chut me tera baap ka roz teri maa pair padti hai mc 🦶💦",
    "teri maa ke bhosde me tera baap ka roz teri maa haath jodti hai tmkc 🙏💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chhod ke jaata hai bkl 🚶💦",
    "teri maa ki chut me tera baap ka roz teri maa ko rulaata hai mc 😭💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko maarta hai tmkc 🥊💦",
    "teri maa ki bur me tera baap ka roz teri maa ko gaali deta hai bkl 🤬💦",
    "teri maa ki chut me tera baap ka roz teri maa ko jhoot bolta hai mc 🗣️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko dhokha deta hai tmkc 💔💦",
    "teri maa ki bur me tera baap ka roz teri maa ko akela chhodta hai bkl 🚪💦",
    "teri maa ki chut me tera baap ka roz teri maa ka dil todta hai mc 💔💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ka khaana khata hai tmkc 🍽️💦",
    "teri maa ki bur me tera baap ka roz teri maa ka paisa udata hai bkl 💸💦",
    "teri maa ki chut me tera baap ka roz teri maa ki kamai peeta hai mc 🍺💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ka joota chaat-ta hai tmkc 👞💦",
    "teri maa ki bur me tera baap ka roz teri maa ke pair chumta hai bkl 🦶💦",
    "teri maa ki chut me tera baap ka roz teri maa ke aage girta hai mc 🧎💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ke saamne rota hai tmkc 😭💦",
    "teri maa ki bur me tera baap ka roz teri maa ke bina marta hai bkl 💀💦",
    "teri maa ki chut me tera baap ka roz teri maa ke liye jeeta hai mc ❤️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ke naam ka diya jalata hai tmkc 🪔💦",
    "teri maa ki bur me tera baap ka roz teri maa ko dhoondhta hai bkl 🔍💦",
    "teri maa ki chut me tera baap ka roz teri maa ko bulata hai mc 📢💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ka intezaar karta hai tmkc ⏳💦",
    "teri maa ki bur me tera baap ka roz teri maa se baat karta hai bkl 💬💦",
    "teri maa ki chut me tera baap ka roz teri maa ko khabar deta hai mc 📰💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko message karta hai tmkc 📩💦",
    "teri maa ki bur me tera baap ka roz teri maa ko call karta hai bkl 📞💦",
    "teri maa ki chut me tera baap ka roz teri maa ko video lagata hai mc 📹💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko photo bhejta hai tmkc 📷💦",
    "teri maa ki bur me tera baap ka roz teri maa ko gaana sunata hai bkl 🎧💦",
    "teri maa ki chut me tera baap ka roz teri maa ko shayari sunata hai mc 📜💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko kavita padhta hai tmkc 📖💦",
    "teri maa ki bur me tera baap ka roz teri maa ko kahani sunata hai bkl 📚💦",
    "teri maa ki chut me tera baap ka roz teri maa ko lori gaata hai mc 🎵💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko sulaata hai tmkc 😴💦",
    "teri maa ki bur me tera baap ka roz teri maa ko jagata hai bkl ⏰💦",
    "teri maa ki chut me tera baap ka roz teri maa ko nahlata hai mc 🚿💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko kapde pehnaata hai tmkc 👗💦",
    "teri maa ki bur me tera baap ka roz teri maa ko sajaata hai bkl 💄💦",
    "teri maa ki chut me tera baap ka roz teri maa ko mehndi lagata hai mc 🌿💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko bindi lagata hai tmkc 🔴💦",
    "teri maa ki bur me tera baap ka roz teri maa ko sindoor bharta hai bkl 🟥💦",
    "teri maa ki chut me tera baap ka roz teri maa ko mangalsutra pehnaata hai mc 📿💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko bangles pehnaata hai tmkc 💫💦",
    "teri maa ki bur me tera baap ka roz teri maa ko payal pehnaata hai bkl 🔔💦",
    "teri maa ki chut me tera baap ka roz teri maa ko nath pehnaata hai mc 💍💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko kangan pehnaata hai tmkc 💫💦",
    "teri maa ki bur me tera baap ka roz teri maa ko jhumka deta hai bkl 💎💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chudi deta hai mc 📿💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko sari deta hai tmkc 👗💦",
    "teri maa ki bur me tera baap ka roz teri maa ko blush deta hai bkl 💄💦",
    "teri maa ki chut me tera baap ka roz teri maa ko perfume deta hai mc 🧴💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko kajal lagata hai tmkc 🖤💦",
    "teri maa ki bur me tera baap ka roz teri maa ko lipstick lagata hai bkl 💋💦",
    "teri maa ki chut me tera baap ka roz teri maa ko powder lagata hai mc 🧴💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko cream lagata hai tmkc 🧴💦",
    "teri maa ki bur me tera baap ka roz teri maa ko thanda lagata hai bkl ❄️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko garmi lagti hai mc 🥵💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko AC chahiye tmkc ❄️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko cooler chahiye bkl 🌀💦",
    "teri maa ki chut me tera baap ka roz teri maa ko pankha chahiye mc 🪭💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chhata chahiye tmkc ☂️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chappal chahiye bkl 🩴💦",
    "teri maa ki chut me tera baap ka roz teri maa ko joota chahiye mc 👠💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko purse chahiye tmkc 👛💦",
    "teri maa ki bur me tera baap ka roz teri maa ko mobile chahiye bkl 📱💦",
    "teri maa ki chut me tera baap ka roz teri maa ko recharge chahiye mc 📲💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko net chahiye tmkc 📶💦",
    "teri maa ki bur me tera baap ka roz teri maa ko TV chahiye bkl 📺💦",
    "teri maa ki chut me tera maa ka roz serial dekhta hai mc 📺💦",
    "teri maa ke bhosde me tera baap ka roz remote chhint-ta hai tmkc 📱💦",
    "teri maa ki bur me tera baap ka roz channel badalta hai bkl 🔁💦",
    "teri maa ki chut me tera baap ka roz volume badhta hai mc 🔊💦",
    "teri maa ke bhosde me tera baap ka roz mute karta hai tmkc 🔇💦",
    "teri maa ki bur me tera baap ka roz news dekhta hai bkl 📰💦",
    "teri maa ki chut me tera baap ka roz cricket dekhta hai mc 🏏💦",
    "teri maa ke bhosde me tera baap ka roz movie dekhta hai tmkc 🎬💦",
    "teri maa ki bur me tera baap ka roz gaana sunta hai bkl 🎵💦",
    "teri maa ki chut me tera baap ka roz podcast sunta hai mc 🎙️💦",
    "teri maa ke bhosde me tera baap ka roz reels dekhta hai tmkc 📲💦",
    "teri maa ki bur me tera baap ka roz scroll karta hai bkl 📜💦",
    "teri maa ki chut me tera baap ka roz like karta hai mc 👍💦",
    "teri maa ke bhosde me tera baap ka roz comment karta hai tmkc 💬💦",
    "teri maa ki bur me tera baap ka roz share karta hai bkl 🔁💦",
    "teri maa ki chut me tera baap ka roz save karta hai mc 💾💦",
    "teri maa ke bhosde me tera baap ka roz screenshot leta hai tmkc 📸💦",
    "teri maa ki bur me tera baap ka roz gallery bharta hai bkl 🖼️💦",
    "teri maa ki chut me tera baap ka roz memory full karta hai mc 💾💦",
    "teri maa ke bhosde me tera baap ka roz storage khatam karta hai tmkc 📦💦",
    "teri maa ki bur me tera baap ka roz folder banata hai bkl 📁💦",
    "teri maa ki chut me tera baap ka roz album banata hai mc 🗂️💦",
    "teri maa ke bhosde me tera baap ka roz backup leta hai tmkc 💾💦",
    "teri maa ki bur me tera baap ka roz restore karta hai bkl ♻️💦",
    "teri maa ki chut me tera baap ka roz cloud chadhta hai mc ☁️💦",
    "teri maa ke bhosde me tera baap ka roz drive bharta hai tmkc 🚗💦",
    "teri maa ki bur me tera baap ka roz link bhejta hai bkl 🔗💦",
    "teri maa ki chut me tera baap ka roz forward karta hai mc ➡️💦",
    "teri maa ke bhosde me tera baap ka roz group me daalta hai tmkc 👥💦",
    "teri maa ki bur me tera baap ka roz channel me daalta hai bkl 📢💦",
    "teri maa ki chut me tera baap ka roz story lagata hai mc 📱💦",
    "teri maa ke bhosde me tera baap ka roz status lagata hai tmkc 💬💦",
    "teri maa ki bur me tera baap ka roz bio badalta hai bkl 📝💦",
    "teri maa ki chut me tera baap ka roz dp badalta hai mc 🖼️💦",
    "teri maa ke bhosde me tera baap ka roz naam badalta hai tmkc 🏷️💦",
    "teri maa ki bur me tera baap ka roz block karta hai bkl 🚫💦",
    "teri maa ki chut me tera baap ka roz unblock karta hai mc ✅💦",
    "teri maa ke bhosde me tera baap ka roz last seen chhupata hai tmkc 👁️💦",
    "teri maa ki bur me tera baap ka roz online aata hai bkl 🟢💦",
    "teri maa ki chut me tera baap ka roz offline jaata hai mc ⚫💦",
    "teri maa ke bhosde me tera baap ka roz typing karta hai tmkc ⌨️💦",
    "teri maa ki bur me tera baap ka roz voice note bhejta hai bkl 🎙️💦",
    "teri maa ki chut me tera baap ka roz video call karta hai mc 📹💦",
    "teri maa ke bhosde me tera baap ka roz call kaatta hai tmkc 📞💦",
    "teri maa ki bur me tera baap ka roz call back karta hai bkl 🔙💦",
    "teri maa ki chut me tera baap ka roz miss call deta hai mc 📵💦",
    "teri maa ke bhosde me tera baap ka roz message padhta hai tmkc 📩💦",
    "teri maa ki bur me tera baap ka roz reply nahi karta bkl 🚫💦",
    "teri maa ki chut me tera baap ka roz seen karta hai mc 👀💦",
    "teri maa ke bhosde me tera baap ka roz ignore karta hai tmkc 🙈💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chidhata hai bkl 😤💦",
    "teri maa ki chut me tera baap ka roz teri maa se ladta hai mc 🥊💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko manata hai tmkc 🤝💦",
    "teri maa ki bur me tera baap ka roz teri maa ko hasata hai bkl 🤣💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chidhata hai mc 😜💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko tang karta hai tmkc 😝💦",
    "teri maa ki bur me tera baap ka roz teri maa ko gudgudi karta hai bkl 🪶💦",
    "teri maa ki chut me tera baap ka roz teri maa ko pakadta hai mc 🤲💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko kheenchta hai tmkc 🧲💦",
    "teri maa ki bur me tera baap ka roz teri maa ko uthata hai bkl 💪💦",
    "teri maa ki chut me tera baap ka roz teri maa ko patakta hai mc 💥💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko ulta karta hai tmkc 🔄💦",
    "teri maa ki bur me tera baap ka roz teri maa ko seedha karta hai bkl 📏💦",
    "teri maa ki chut me tera baap ka roz teri maa ko ghumata hai mc 🌀💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko jhukata hai tmkc 🙇💦",
    "teri maa ki bur me tera baap ka roz teri maa ko baithata hai bkl 🪑💦",
    "teri maa ki chut me tera baap ka roz teri maa ko letaata hai mc 🛏️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko sulaata hai tmkc 😴💦",
    "teri maa ki bur me tera baap ka roz teri maa ko jagata hai bkl ⏰💦",
    "teri maa ki chut me tera baap ka roz teri maa ko daudata hai mc 🏃💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko rukwata hai tmkc ✋💦",
    "teri maa ki bur me tera baap ka roz teri maa ko bulata hai bkl 📢💦",
    "teri maa ki chut me tera baap ka roz teri maa ko bhejta hai mc 📤💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko laata hai tmkc 📥💦",
    "teri maa ki bur me tera baap ka roz teri maa ko le jaata hai bkl 🚗💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chhod aata hai mc 🚶💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko wapas laata hai tmkc 🔙💦",
    "teri maa ki bur me tera baap ka roz teri maa ko ghar bhejta hai bkl 🏠💦",
    "teri maa ki chut me tera baap ka roz teri maa ko bazaar le jaata hai mc 🛒💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko sabzi dilata hai tmkc 🥬💦",
    "teri maa ki bur me tera baap ka roz teri maa ko kapde dilata hai bkl 👗💦",
    "teri maa ki chut me tera baap ka roz teri maa ko joote dilata hai mc 👠💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko bangle dilata hai tmkc 💫💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chudi dilata hai bkl 📿💦",
    "teri maa ki chut me tera baap ka roz teri maa ko mobile dilata hai mc 📱💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko makeup dilata hai tmkc 💄💦",
    "teri maa ki bur me tera baap ka roz teri maa ko perfume dilata hai bkl 🧴💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chocolate dilata hai mc 🍫💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko ice cream dilata hai tmkc 🍦💦",
    "teri maa ki bur me tera baap ka roz teri maa ko samosa dilata hai bkl 🥟💦",
    "teri maa ki chut me tera baap ka roz teri maa ko jalebi dilata hai mc 🍥💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko kulfi dilata hai tmkc 🍦💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chai pilata hai bkl ☕💦",
    "teri maa ki chut me tera baap ka roz teri maa ko thandai pilata hai mc 🥛💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko lassi pilata hai tmkc 🥛💦",
    "teri maa ki bur me tera baap ka roz teri maa ko shikanji pilata hai bkl 🥤💦",
    "teri maa ki chut me tera baap ka roz teri maa ko nariyal pilata hai mc 🥥💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko paani pilata hai tmkc 💧💦",
    "teri maa ki bur me tera baap ka roz teri maa ko dawa deta hai bkl 💊💦",
    "teri maa ki chut me tera baap ka roz teri maa ko tonic deta hai mc 🧪💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko injection lagwata hai tmkc 💉💦",
    "teri maa ki bur me tera baap ka roz teri maa ko doctor dikhata hai bkl 🩺💦",
    "teri maa ki chut me tera baap ka roz teri maa ka ilaaj karwata hai mc 🏥💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ka checkup karwata hai tmkc 📋💦",
    "teri maa ki bur me tera baap ka roz teri maa ka report laata hai bkl 📄💦",
    "teri maa ki chut me tera baap ka roz teri maa ko hospital le jaata hai mc 🚑💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko dawai dilata hai tmkc 💊💦",
    "teri maa ki bur me tera baap ka roz teri maa ko aaram karwata hai bkl 🛏️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko khana khilata hai mc 🍛💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko paani pilata hai tmkc 💧💦",
    "teri maa ki bur me tera baap ka roz teri maa ko odhata hai bkl 🧣💦",
    "teri maa ki chut me tera baap ka roz teri maa ko pasina pochta hai mc 💧💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko hawa karta hai tmkc 🌬️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko jhaadu karta hai bkl 🧹💦",
    "teri maa ki chut me tera baap ka roz teri maa ko kapde deta hai mc 👕💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko nahlata hai tmkc 🚿💦",
    "teri maa ki bur me tera baap ka roz teri maa ke baal sanwarrta hai bkl 💇💦",
    "teri maa ki chut me tera baap ka roz teri maa ko tayyar karta hai mc 💅💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko sajaata hai tmkc 💄💦",
    "teri maa ki bur me tera baap ka roz teri maa ko le jaata hai bkl 🚗💦",
    "teri maa ki chut me tera baap ka roz teri maa ko ghumata hai mc 🎡💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko cinema le jaata hai tmkc 🎬💦",
    "teri maa ki bur me tera baap ka roz teri maa ko park le jaata hai bkl 🌳💦",
    "teri maa ki chut me tera baap ka roz teri maa ko mandir le jaata hai mc 🛕💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko mela ghumata hai tmkc 🎪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko beach le jaata hai bkl 🏖️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko pahad le jaata hai mc ⛰️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko gaon le jaata hai tmkc 🏡💦",
    "teri maa ki bur me tera baap ka roz teri maa ko sheher le jaata hai bkl 🏙️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko hotel le jaata hai mc 🏨💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko room le jaata hai tmkc 🚪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko bistar pe letaata hai bkl 🛏️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko kambal odhata hai mc 🧣💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko light band karta hai tmkc 💡💦",
    "teri maa ki bur me tera baap ka roz teri maa ko darwaza band karta hai bkl 🚪💦",
    "teri maa ki chut me tera baap ka roz teri maa ko taala lagata hai mc 🔒💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko parda daalta hai tmkc 🪟💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chup karata hai bkl 🤫💦",
    "teri maa ki chut me tera baap ka roz teri maa ko dheere karata hai mc 🔉💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko kaan me bolta hai tmkc 👂💦",
    "teri maa ki bur me tera baap ka roz teri maa ko hasata hai bkl 🤭💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chidhata hai mc 😜💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko gudgudi karta hai tmkc 🪶💦",
    "teri maa ki bur me tera baap ka roz teri maa ko kheenchta hai bkl 🧲💦",
    "teri maa ki chut me tera baap ka roz teri maa ko dabochta hai mc 🤗💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko dabaata hai tmkc 🫂💦",
    "teri maa ki bur me tera baap ka roz teri maa ko paltata hai bkl 🔄💦",
    "teri maa ki chut me tera baap ka roz teri maa ko uthata hai mc 💪💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko giraftaar karta hai tmkc 🤲💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chhodta hai bkl 🚶💦",
    "teri maa ki chut me tera baap ka roz teri maa ko dhoondhta hai mc 🔍💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko yaad karta hai tmkc 💭💦",
    "teri maa ki bur me tera baap ka roz teri maa ko bulata hai bkl 📢💦",
    "teri maa ki chut me tera baap ka roz teri maa ko manata hai mc 🤝💦",
    "teri maa ke bhosde me tera baap ka roz teri maa se milta hai tmkc 🫂💦",
    "teri maa ki bur me tera baap ka roz teri maa ke saath sota hai bkl 🛏️💦",
    "teri maa ki chut me tera baap ka roz teri maa ke saath uthta hai mc 🌅💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ke saath khaata hai tmkc 🍽️💦",
    "teri maa ki bur me tera baap ka roz teri maa ke saath chai peeta hai bkl ☕💦",
    "teri maa ki chut me tera baap ka roz teri maa ke saath baithta hai mc 🪑💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ke saath hasata hai tmkc 😂💦",
    "teri maa ki bur me tera baap ka roz teri maa ke saath rota hai bkl 😭💦",
    "teri maa ki chut me tera baap ka roz teri maa ke saath jeeta hai mc ❤️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ke saath marta hai tmkc 💀💦",
    "teri maa ki bur me tera baap ka roz teri maa ke saath chudta hai bkl 💦💦",
    "teri maa ki chut me tera baap ka roz teri maa ke saath chudta hai aur tu dekh raha hai mc 👀💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur tu chai laata hai tmkc ☕💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur tu bistar lagata hai bkl 🛏️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur tu darwaza band karta hai mc 🚪💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur tu taali bajaata hai tmkc 👏💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur tu count karta hai bkl 🔢💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur tu timer lagata hai mc ⏱️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur tu video banata hai tmkc 📹💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur tu reel daalta hai bkl 📲💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur tu viral karta hai mc 📈💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur tu paisa kamata hai tmkc 💰💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur tu kharcha karta hai bkl 💸💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur tu EMI bharta hai mc 🏦💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur tu loan leta hai tmkc 📉💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur tu byaj deta hai bkl 📈💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur tu karza chukata hai mc 🧾💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur tu sasta padta hai tmkc 🪙💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur tu free me dekhta hai bkl 🎟️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur tu bina ticket ghusa hai mc 🚪💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur tu pakda gaya tmkc 🤚💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur tu bhaag gaya bkl 🏃💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur tu chhup gaya mc 🙈💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur tu deewar ke peeche hai tmkc 🧱💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur tu khidki se jhaankta hai bkl 🪟💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur tu chhat pe chadha hai mc 🏠💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur tu seene pe haath rakhta hai tmkc 🫀💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur tu matha peeta hai bkl 🤦💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur tu bhagwan ko yaad karta hai mc 🙏💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur tu mummy mummy chillata hai tmkc 📢💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa tera naam leti hai bkl 🗣️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa ro deti hai mc 😭💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa has deti hai tmkc 🤣💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa gaali deti hai bkl 🤬💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa chillati hai mc 😱💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa paseena pochti hai tmkc 💧💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa paani maangti hai bkl 🥤💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa thak jaati hai mc 😩💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa so jaati hai tmkc 😴💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa kharrati leti hai bkl 💤💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa ke sapne aate hain mc 💭💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa subah uthti hai tmkc 🌅💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa chai banati hai bkl ☕💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa nashta banati hai mc 🍳💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa tiffin deti hai tmkc 🍱💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa ko kamar dard hai bkl 🦴💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa ko dawai chahiye mc 💊💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa doctor ke paas jaati hai tmkc 🩺💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur doctor bola rest karo bkl 🛏️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur doctor bola aaram karo mc 😌💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa phir bhi chudti hai tmkc 💦💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa ko aadat pad gayi bkl 😵‍💫💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bina chudai so nahi sakti mc 🌙💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bhookh bhool jaati hai tmkc 🍽️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa ka wazan girta hai bkl ⚖️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa jawaan dikhti hai mc ✨💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa ko log poochte hain raaz tmkc ❓💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai malish hai bkl 💆💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai yoga hai mc 🧘💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai exercise hai tmkc 💪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai physio hai bkl 🩺💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai therapy hai mc 🧠💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai meditation hai tmkc 🕉️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai pranayam hai bkl 🌬️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai acupressure hai mc 👆💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai chiro hai tmkc 🤲💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai naturopathy hai bkl 🌿💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai homeopathy hai mc 💧💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai ayurveda hai tmkc 🌱💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai unani hai bkl 🍶💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai siddha hai mc 🧪💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai allopathy hai tmkc 💊💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai surgery hai bkl 🔪💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai transplant hai mc 🫀💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai implant hai tmkc 🦴💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai plastic hai bkl 💎💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai silicon hai mc 🧴💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai botox hai tmkc 💉💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai filler hai bkl 🧪💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai laser hai mc 🔦💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai threading hai tmkc 🧵💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai waxing hai bkl 🕯️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai facial hai mc 🧖💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai cleanup hai tmkc 🧽💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai bleach hai bkl 🧴💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai polish hai mc ✨💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai manicure hai tmkc 💅💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai pedicure hai bkl 🦶💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai spa hai mc 🛁💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai massage hai tmkc 💆💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai steam hai bkl ♨️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai sauna hai mc 🧖💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai jacuzzi hai tmkc 🫧💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai pool hai bkl 🏊💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai swim hai mc 🥽💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai dive hai tmkc 🤿💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai float hai bkl 🛟💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai surf hai mc 🏄💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai scuba hai tmkc 🤿💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai snorkel hai bkl 🐠💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai rafting hai mc 🛶💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai kayak hai tmkc 🚣💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai canoe hai bkl 🛶💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai yacht hai mc ⛵💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai cruise hai tmkc 🚢💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai ferry hai bkl ⛴️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai boat hai mc 🚤💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai ship hai tmkc 🚢💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai titanic hai bkl 🧊💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai doob gayi mc 🌊💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai bachao tmkc 🆘💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai dubki maari bkl 🤿💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai paani bhar gaya mc 🫧💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai saans ruki tmkc 🫁💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai bacha lo bkl 🫂💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai kinara dikhao mc 🧭💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai rassi phenko tmkc 🪢💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai naav bhejo bkl 🛶💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai helicopter bhejo mc 🚁💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai rescue bhejo tmkc 🚑💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai coast guard bulao bkl 🚤💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai navy bulao mc ⚓💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai army bulao tmkc 🎖️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai police bulao bkl 🚔💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai media bulao mc 📺💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai neta bulao tmkc 🎩💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai mantri bulao bkl 🏛️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai PM bulao mc 🏢💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai DM bulao tmkc 📋💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai SDM bulao bkl 🗂️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tehsildar bulao mc 🖊️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai patwari bulao tmkc 📐💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai nambardar bulao bkl 🧑‍🌾💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai pradhan bulao mc 🪑💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai sarpanch bulao tmkc 🏡💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai mukhiya bulao bkl 👑💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai chaudhary bulao mc 🎖️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai thakur bulao tmkc 🏰💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai pandit bulao bkl 🕉️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai maulvi bulao mc 🕌💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai padri bulao tmkc ⛪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai granthi bulao bkl 🪯💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai bhikshu bulao mc 🧘💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai ojha bulao tmkc 🔮💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai baba bulao bkl 🧙💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tantrik bulao mc 🪄💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai jyotish bulao tmkc 🔯💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai hastrekha bulao bkl ✋💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai kundli bulao mc 📜💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai rashi bulao tmkc ⭐💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai grah bulao bkl 🪐💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai shani bulao mc 🪐💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai rahu bulao tmkc ☄️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai ketu bulao bkl 🌑💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai mangal bulao mc 🔴💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai budh bulao tmkc 🟢💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai guru bulao bkl 🟡💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai shukra bulao mc ⚪💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai chandra bulao tmkc 🌙💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai surya bulao bkl ☀️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai aakash bulao mc 🌌💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai prithvi bulao tmkc 🌍💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai paatal bulao bkl 🕳️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai swarg bulao mc ☁️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai narak bulao tmkc 🔥💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai yamraj bulao bkl 💀💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai chitragupt bulao mc 📖💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai hisaab do tmkc 📊💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai moksh do bkl 🕉️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai mukti do mc 🔓💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai janam do tmkc 👶💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai jeevan do bkl 🌱💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai pyaar do mc ❤️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai sukh do tmkc 😊💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai shanti do bkl 🕊️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai dhairya do mc 🧘💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai himmat do tmkc 💪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai sahara do bkl 🦯💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai khana do mc 🍛💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai paani do tmkc 💧💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai kapda do bkl 👕💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai ghar do mc 🏠💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai jagah do tmkc 🛏️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai jagah kam hai bkl 📏💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai chhoti hai mc 🐜💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tang hai tmkc 📐💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai band hai bkl 🚫💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai khula hai mc 🚪💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai khol do tmkc 🔓💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai band karo bkl 🔒💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai andar aao mc 🚶💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai bahar jao tmkc 🚪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai ruko bkl ✋💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai chalo mc 🏃💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai dheere tmkc 🔉💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tez karo bkl 🔊💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai aur zor se mc 💥💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai aur andar tmkc ⬇️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai aur upar bkl ⬆️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai aur neeche mc ⬇️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai aur aage tmkc ➡️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai aur peeche bkl ⬅️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai aur left mc ⬅️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai aur right tmkc ➡️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai bas karo bkl 🛑💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai bas nahi mc 😩💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai fir se tmkc 🔁💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai ek aur baar bkl 1️⃣💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai do aur baar mc 2️⃣💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teen baar tmkc 3️⃣💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai chaar baar bkl 4️⃣💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai paanch baar mc 5️⃣💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai das baar tmkc 🔟💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai sau baar bkl 💯💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai hazaar baar mc 🔢💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai lakh baar tmkc 🔢💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai crore baar bkl ♾️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai anant baar mc ♾️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai kabhi khatam nahi tmkc 🔁💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai chalta rehta hai bkl ⚙️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai rukta nahi mc ⏳💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai thakta nahi tmkc 💪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai haarta nahi bkl 🏆💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai jhukta nahi mc 🧍💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai rukega nahi tmkc 🚀💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai chalta rahega bkl ➡️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai aage badhta rahega mc ⏩💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai peeche nahi hatega tmkc ⏪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda hai bkl 🕳️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tera baap ka ghar hai mc 🏠💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tera kya hai tmkc ❓💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu to guest hai bkl 🎟️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka hai mc 🗑️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina paishe ka hai tmkc 🪙💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina akal ka hai bkl 🧠💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka loda hai mc 🍆💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina shakal ka hai tmkc 🙈💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina baal ka hai bkl 👨‍🦲💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina daant ka hai mc 🦷💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina dimaag ka hai tmkc 🧠💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina himmat ka hai bkl 🪂💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina izzat ka hai mc 🎩💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina naam ka hai tmkc 🏷️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina ghar ka hai bkl 🏚️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam dhanda ka hai mc 💼💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina padhai ka hai tmkc 📚💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina nokri ka hai bkl 📄💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina talent ka hai mc 🎭💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka aadmi hai tmkc 🧍💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ki aurat hai bkl 👩💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka bachcha hai mc 👶💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka budha hai tmkc 👴💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka mara hai bkl ⚰️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka bhikari hai mc 🥣💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka chuha hai tmkc 🐀💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka kida hai bkl 🐛💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka jhaadi hai mc 🌿💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka patthar hai tmkc 🪨💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ki mitti hai bkl 🏜️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka dhool hai mc 🌫️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka kachra hai tmkc 🗑️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka maila hai bkl 🤢💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka gandagi hai mc 🪣💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka bhosda hai tmkc 🕳️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka loda hai bkl 🍆💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka chut hai mc 💦💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka gaand hai tmkc 🍑💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka chhed hai bkl 🕳️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka gaddha hai mc 🕳️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka kuaan hai tmkc 🪣💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka samundar hai bkl 🌊💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka pahad hai mc ⛰️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka jangal hai tmkc 🌲💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka registaan hai bkl 🏜️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka sheher hai mc 🏙️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka gaon hai tmkc 🏡💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka mulk hai bkl 🗺️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka sansar hai mc 🌍💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka brahmand hai tmkc 🌌💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka bhagwan hai bkl 🕉️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka shaitan hai mc 😈💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka farishta hai tmkc 😇💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka jinn hai bkl 🧞💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka bhoot hai mc 👻💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka pisaach hai tmkc 🧟💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka chudail hai bkl 🧙‍♀️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka daayan hai mc 🧹💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka jogan hai tmkc 🧘‍♀️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka sadhu hai bkl 🧘💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka sant hai mc 🙏💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka guru hai tmkc 🧑‍🏫💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka chela hai bkl 🧑‍🎓💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka shishya hai mc 📚💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka ustad hai tmkc 🎓💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka khiladi hai bkl 🏅💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka hero hai mc 🦸💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka villain hai tmkc 🦹💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka joker hai bkl 🃏💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka clown hai mc 🤡💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka tamasha hai tmkc 🎪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka circus hai bkl 🎠💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka mela hai mc 🎡💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka naach hai tmkc 💃💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka gana hai bkl 🎤💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka baja hai mc 🥁💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka dhol hai tmkc 🪘💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka shor hai bkl 📢💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka shor-sharaba hai mc 🔊💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka hungama hai tmkc 💥💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka bawaal hai bkl 🌪️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka kalesh hai mc 🥊💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka jhagda hai tmkc 🗣️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka ladai hai bkl 🤼💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka maara hai mc 🩹💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka pitta hai tmkc 🥊💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka ghisat-ta hai bkl 🧎💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka ronda hai mc 🚶💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka bhatakta hai tmkc 🧭💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka ghumta hai bkl 🌀💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka kho jaata hai mc 🗺️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka doobta hai tmkc 🌊💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka jal jaata hai bkl 🔥💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka pighalta hai mc 🫠💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka sookhta hai tmkc 🍂💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka tut-ta hai bkl 🧱💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka girta hai mc 📉💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka bikta hai tmkc 🏷️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka sasta hai bkl 💸💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka udhaar hai mc 🧾💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka karza hai tmkc 🏦💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka byaj hai bkl 📈💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka bhaari hai mc ⚖️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka bojh hai tmkc 🎒💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka sar pe hai bkl 🧠💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka dil pe hai mc ❤️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka aankh pe hai tmkc 👁️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka naak pe hai bkl 👃💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka kaan pe hai mc 👂💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka jeebh pe hai tmkc 👅💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka daant pe hai bkl 🦷💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka hoth pe hai mc 👄💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka gaal pe hai tmkc 😊💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka matha pe hai bkl 🤯💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka gale pe hai mc 🗣️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka kandhe pe hai tmkc 💪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka kamar pe hai bkl 🦴💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka ghutne pe hai mc 🦵💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka pair pe hai tmkc 🦶💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka ungli pe hai bkl 👆💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka nakhoon pe hai mc 💅💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka til pe hai tmkc ⚫💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka baal pe hai bkl 🪶💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka paseena pe hai mc 💧💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka khoon pe hai tmkc 🩸💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka haddi pe hai bkl 🦴💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka maas pe hai mc 🥩💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka chamdi pe hai tmkc 🩹💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka rog pe hai bkl 🦠💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka dawa pe hai mc 💊💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka ilaaj pe hai tmkc 🩺💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka hospital pe hai bkl 🏥💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka doctor pe hai mc 👨‍⚕️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka nurse pe hai tmkc 👩‍⚕️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka ward pe hai bkl 🛏️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka ICU pe hai mc 🫁💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka OT pe hai tmkc 🔪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka bandage pe hai bkl 🩹💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka injection pe hai mc 💉💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka saline pe hai tmkc 💧💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka stretcher pe hai bkl 🛌💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka ambulance pe hai mc 🚑💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka mortuary pe hai tmkc ⚰️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka shamshan pe hai bkl 🪦💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka kabristan pe hai mc 🕌💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka mazaar pe hai tmkc 🕌💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka dargah pe hai bkl 🕋💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka mandir pe hai mc 🛕💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka masjid pe hai tmkc 🕌💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka girja pe hai bkl ⛪💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka gurudwara pe hai mc 🪯💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka vihar pe hai tmkc 🛕💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka math pe hai bkl 🧘💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka akhada pe hai mc 🤼💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka maidan pe hai tmkc 🏟️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka stadium pe hai bkl 🏟️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka ground pe hai mc 🏏💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka pitch pe hai tmkc 🏏💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka wicket pe hai bkl 🏏💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka ball pe hai mc ⚾💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka bat pe hai tmkc 🏏💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka pad pe hai bkl 🧤💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka helmet pe hai mc ⛑️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka umpire pe hai tmkc 🧑‍⚖️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka score pe hai bkl 📊💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka trophy pe hai mc 🏆💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka medal pe hai tmkc 🥇💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka award pe hai bkl 🎖️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka shohrat pe hai mc 🌟💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka izzat pe hai tmkc 🎩💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka naam pe hai bkl 🏷️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka shakal pe hai mc 🙈💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka akal pe hai tmkc 🧠💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka dil pe hai bkl ❤️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka jaan pe hai mc 🫀💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka rooh pe hai tmkc 👻💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka dharam pe hai bkl 🕉️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka karam pe hai mc 📿💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka paap pe hai tmkc 😈💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka punya pe hai bkl 😇💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka swarg pe hai mc ☁️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka narak pe hai tmkc 🔥💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka yam pe hai bkl 💀💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka kaal pe hai mc ⏳💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka samay pe hai tmkc 🕰️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka duniya pe hai bkl 🌍💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka brahmand pe hai mc 🌌💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka bhagwan pe hai tmkc 🕉️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai tu bina kaam ka teri maa pe hai bkl 👩💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse upar hai mc 🕳️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse badi hai tmkc 💦💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse gehra hai bkl 🕳️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse garm hai mc 🥵💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse chaudi hai tmkc 💦💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse gandi hai bkl 🤢💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse pyaara hai mc ❤️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse badi hai tmkc 💦💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse mehngi hai bkl 💎💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse sasta hai mc 🪙💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse nayi hai tmkc ✨💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse purani hai bkl 🕰️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse lamba hai mc 📏💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse chhoti hai tmkc 📐💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse moti hai bkl 🍑💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse patla hai mc 📄💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse soft hai tmkc 🧸💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse kadak hai bkl 💪💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse mazboot hai mc 🧱💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse komal hai tmkc 🌸💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse taiz hai bkl ⚡💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse dheema hai mc 🐢💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse chalak hai tmkc 🦊💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse seedhi hai bkl 🧍💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse tedha hai mc 🌀💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse ajeeb hai tmkc 🤪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse anokhi hai bkl 🌈💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse famous hai mc 🌟💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse viral hai tmkc 📈💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse trend me hai bkl 🔥💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse top pe hai mc 🥇💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse best hai tmkc 💯💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse number one hai bkl 1️⃣💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse aage hai mc ⏩💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse peeche hai tmkc ⏪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse andar hai bkl ⬇️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse bahar hai mc ⬆️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse oopar hai tmkc 🆙💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse neeche hai bkl 🆗💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse bada hai mc 🐘💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse chhoti hai tmkc 🐜💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse pyaari hai bkl 🥰💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse ganda hai mc 🤢💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse saaf hai tmkc 🧼💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse maili hai bkl 🪣💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse gehra hai mc 🕳️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse uchi hai tmkc ⛰️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse neevi hai bkl 🕳️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse aage hai mc ➡️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse peeche hai tmkc ⬅️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse tedi hai bkl 🌀💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse seedha hai mc 📏💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse gol hai tmkc ⭕💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse chaukor hai bkl 🔲💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse lamba hai mc 📐💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse chaudi hai tmkc 🛣️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse patli hai bkl ➖💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse mota hai mc ➕💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse halki hai tmkc 🪶💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse bhaari hai bkl ⚖️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse garam hai mc 🔥💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse thandi hai tmkc 🧊💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse nayi hai bkl ✨💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse purana hai mc 🕰️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse mazedar hai tmkc 😋💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse bekar hai bkl 😑💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse badhiya hai mc 👍💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse ghatiya hai tmkc 👎💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse mast hai bkl 🤤💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse jhakkas hai mc 💥💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse faadu hai tmkc 🚀💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse top class hai bkl 🎩💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse first class hai mc 🥇💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse VIP hai tmkc 👑💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse premium hai bkl 💎💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse khass hai mc 🌟💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse khaas hai tmkc ✨💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse alag hai bkl 🦄💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse nirala hai mc 🎨💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse anmol hai tmkc 💰💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse kimti hai bkl 💎💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse sasta hai mc 🪙💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse free hai tmkc 🆓💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse open hai bkl 🔓💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse band hai mc 🔒💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse sabki hai tmkc 🌍💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse meri hai bkl 🫶💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda sabse tera hai mc 🤝💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur sabse hamari hai tmkc 👨‍👩‍👦💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut sabse apni hai bkl ❤️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda ghar hai mc 🏠💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur ghar hai tmkc 🏡💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut ghar hai bkl 🏘️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda ghar hai mc 🏚️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera ghar hai tmkc 🏕️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera ghar hai bkl ⛺💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera ghar hai mc 🏠💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda teri maa ka ghar hai tmkc 🏡💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut teri maa ka ghar hai bkl 🏘️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera baap ka ghar hai mc 🏚️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera baap ka ghar hai tmkc 🏕️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera baap ka ghar hai bkl ⛺💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera khandaan ka ghar hai mc 👨‍👩‍👧‍👦💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera khandaan ka ghar hai tmkc 🏘️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera khandaan ka ghar hai bkl 🏡💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera vansh ka ghar hai mc 🏚️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera vansh ka ghar hai tmkc 🏕️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera vansh ka ghar hai bkl ⛺💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera gotra ka ghar hai mc 🏠💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera gotra ka ghar hai tmkc 🏡💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera gotra ka ghar hai bkl 🏘️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera kul ka ghar hai mc 🏚️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera kul ka ghar hai tmkc 🏕️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera kul ka ghar hai bkl ⛺💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera sab kuch hai mc 💯💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera sab kuch hai tmkc 🌟💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera sab kuch hai bkl ❤️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera jeevan hai mc 🌱💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera jeevan hai tmkc 🫀💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera jeevan hai bkl 💓💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera sansaar hai mc 🌍💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera sansaar hai tmkc 🌌💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera sansaar hai bkl ♾️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera sab kuch hai mc 🙏💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera sab kuch hai tmkc 🕉️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera sab kuch hai bkl 🛕💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera mandir hai mc 🛕💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera mandir hai tmkc ⛩️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera mandir hai bkl 🕌💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera teerth hai mc 🚩💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera teerth hai tmkc ⛪💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera teerth hai bkl 🪯💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera dham hai mc 🧘💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera dham hai tmkc 🙏💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera dham hai bkl 🕉️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera moksh hai mc 🔓💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera moksh hai tmkc 🕊️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera moksh hai bkl ✨💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera sab kuch hai mc 💯💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera sab kuch hai tmkc ❤️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera sab kuch hai bkl 🫶💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera ghar hai mc 🏠💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera ghar hai tmkc 🏡💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera ghar hai bkl 🏘️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera sab kuch hai mc 🌟💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera sab kuch hai tmkc 💫💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera sab kuch hai bkl 🎆💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera jeevan hai mc 🌱💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera jeevan hai tmkc 🫀💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera jeevan hai bkl 💓💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera sab kuch hai mc 🕉️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera sab kuch hai tmkc 🛕💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera sab kuch hai bkl 🙏💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera mandir hai mc 🛕💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera mandir hai tmkc ⛩️💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera mandir hai bkl 🕌💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera sab kuch hai mc 💯💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera sab kuch hai tmkc 🫶💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera sab kuch hai bkl 🥰💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera ghar hai mc 🏠💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera ghar hai tmkc 🏡💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera ghar hai bkl 🏘️💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera sab kuch hai mc 🕉️💦",
    "teri maa ke bhosde me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki bur tera sab kuch hai tmkc 🙏💦",
    "teri maa ki bur me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ki chut tera sab kuch hai bkl 🛕💦",
    "teri maa ki chut me tera baap ka roz teri maa ko chodta hai aur teri maa bolti hai teri maa ka bhosda tera sab kuch hai mc 💯💦",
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
    "gali": Deck(ABUSES),
    "plain": Deck([a for a in ABUSES if "{s}" not in a]),
    "speaker": Deck([a for a in ABUSES if "{s}" in a]),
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
        try:
            if m.from_user is None or m.from_user.id not in sudo_users:
                return await m.reply(
                    "👑 <b><i>𝙋𝙖𝙥𝙖 𝙥𝙚 𝙘𝙤𝙢𝙢𝙖𝙣𝙙 𝙘𝙝𝙖𝙡𝙮𝙚𝙜𝙖 𝙡𝙤𝙙𝙚.</i></b>\n"
                    "Sudo access maang 𝙍𝙀𝙔𝙑𝙀𝙉 se."
                )
            return await func(m, *a, **kw)
        except Exception:
            await report(m, traceback.format_exc())
    return wrapper


def owner_only(func):
    @wraps(func)
    async def wrapper(m: Message, *a, **kw):
        try:
            if m.from_user is None or m.from_user.id != OWNER_ID:
                return await m.reply("👑 <b>Sirf 𝙍𝙀𝙔𝙑𝙀𝙉 papa hi kar sakta hai, lode.</b>")
            return await func(m, *a, **kw)
        except Exception:
            await report(m, traceback.format_exc())
    return wrapper


# ---------------- helpers ----------------

def mention(user) -> str:
    name = html.escape(getattr(user, "first_name", None) or "user")
    return f'<a href="tg://user?id={user.id}">{name}</a>'


def clamp(v: int, lo: int, hi: int) -> int:
    return max(lo, min(v, hi))


def looks_like_gali(text: str) -> bool:
    low = text.lower()
    return any(w in low for w in GALI_WORDS)


def ent_text(m: Message, e) -> str:
    """UTF-16 safe entity text slice."""
    try:
        raw = m.text.encode("utf-16-le")
        return raw[e.offset * 2:(e.offset + e.length) * 2].decode("utf-16-le", "ignore")
    except Exception:
        return ""


def find_target_entity(m: Message):
    """(kind, value, text) ya None. kind = 'user' | 'mention'."""
    if not m.text or not m.entities:
        return None
    for e in m.entities:
        if e.type == "text_mention" and e.user:
            return "user", e.user, ent_text(m, e)
        if e.type == "mention":
            txt = ent_text(m, e)
            if txt:
                return "mention", txt, txt
    return None


async def username_to_html(token: str) -> str:
    try:
        chat = await bot.get_chat(token if token.startswith("@") else "@" + token)
        return mention(chat)
    except Exception:
        return html.escape(token)


async def resolve_target(m: Message, rest: str) -> tuple[str | None, str | None]:
    """Mention entity -> reply -> @user/id -> plain naam -> self. Custom alag."""
    rest = rest or ""

    ent = find_target_entity(m)
    if ent:
        kind, val, etext = ent
        rest = rest.replace(etext, "", 1).strip()
        custom = rest or None
        if kind == "user":
            return mention(val), custom
        return await username_to_html(val), custom

    if m.reply_to_message and m.reply_to_message.from_user:
        return mention(m.reply_to_message.from_user), (rest or None)

    if rest:
        first = rest.split(maxsplit=1)[0]
        tail = rest[len(first):].strip()
        if first.startswith("@"):
            return await username_to_html(first), (tail or None)
        if first.lstrip("-").isdigit():
            try:
                chat = await bot.get_chat(int(first))
                return mention(chat), (tail or None)
            except Exception:
                return f'<a href="tg://user?id={first}">{first}</a>', (tail or None)
        if looks_like_gali(rest):
            if m.from_user:
                return mention(m.from_user), rest
            return None, rest
        return html.escape(rest), None

    if m.from_user:
        return mention(m.from_user), None
    return None, None


async def resolve_spam(m: Message, rest: str) -> tuple[str, str | None]:
    """Spam ke liye: mention/reply target, warna khaali target."""
    rest = rest or ""

    ent = find_target_entity(m)
    if ent:
        kind, val, etext = ent
        rest = rest.replace(etext, "", 1).strip()
        custom = rest or None
        if kind == "user":
            return mention(val), custom
        return await username_to_html(val), custom

    if m.reply_to_message and m.reply_to_message.from_user:
        return mention(m.reply_to_message.from_user), (rest or None)

    return "", (rest or None)


async def resolve_any(m: Message, rest: str) -> tuple[str | None, str | None]:
    rest = rest or ""

    ent = find_target_entity(m)
    if ent:
        kind, val, etext = ent
        rest = rest.replace(etext, "", 1).strip()
        custom = rest or None
        if kind == "user":
            return mention(val), custom
        return await username_to_html(val), custom

    if rest.startswith("@"):
        token = rest.split(maxsplit=1)[0]
        tail = rest[len(token):].strip()
        return await username_to_html(token), (tail or None)

    if rest.lstrip("-").isdigit():
        token = rest.split(maxsplit=1)[0]
        tail = rest[len(token):].strip()
        try:
            chat = await bot.get_chat(int(token))
            return mention(chat), (tail or None)
        except Exception:
            return f'<a href="tg://user?id={token}">{token}</a>', (tail or None)

    if m.reply_to_message and m.reply_to_message.from_user:
        return mention(m.reply_to_message.from_user), (rest or None)

    return None, None


def target_user(m: Message, command: CommandObject):
    if m.reply_to_message and m.reply_to_message.from_user:
        return m.reply_to_message.from_user
    arg = (command.args or "").strip()
    if arg.lstrip("-").isdigit():
        return int(arg)
    return None


async def report(m: Message | None, tb: str) -> None:
    text = f"⚠️ <b>Error</b>\n<pre>{html.escape(tb[-1200:])}</pre>"
    if m is not None:
        with suppress(Exception):
            await m.reply(text)
            return
    with suppress(Exception):
        await bot.send_message(OWNER_ID, text)


def make_text(kind: str, target: str, custom: str | None) -> str:
    if custom:
        body = html.escape(custom)
    else:
        body = DECKS[kind].draw()
        if "{s}" in body:
            body = body.format(s=random.choice(SPEAKERS))
        if flag(0, "fancy"):
            body = fancy(body)
    tail = "" if flag(0, "global_noemoji") else " " + random.choice(TAILS)
    head = f"{target} " if target else ""
    return f"{head}<b><i>{body}</i></b>{tail}"


def split_count(raw: str | None, cap: int):
    if not raw:
        return None, ""
    parts = raw.split(maxsplit=1)
    try:
        n = int(parts[0])
    except (ValueError, IndexError):
        return None, ""
    return clamp(n, 1, cap), (parts[1].strip() if len(parts) > 1 else "")


# ---------------- global error hook ----------------

@dp.errors()
async def on_error(event: ErrorEvent):
    with suppress(Exception):
        await bot.send_message(
            OWNER_ID,
            f"⚠️ <b>Unhandled</b>\n<pre>{html.escape(str(event.exception))[:1200]}</pre>",
        )
    return True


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
        "<code>.bomb &lt;n&gt;</code> — reply / @user / naam / mention\n"
        "<code>.bomb &lt;n&gt; @user &lt;gaali&gt;</code>\n"
        "<code>.gali</code> / <code>.fuck</code> — mixed\n"
        "<code>.plain</code> / <code>.speaker</code>\n"
        "<code>.shayari</code> / <code>.love</code>\n"
        "<code>.spam &lt;n&gt; &lt;text&gt;</code>\n"
        "<code>.cancel</code> <code>.pause</code> <code>.resume</code>\n\n"
        "<b>Sudo — Settings</b>\n"
        "<code>.mode turbo|fast|medium|slow</code>\n"
        "<code>.delay &lt;sec&gt;</code> <code>.limit &lt;n&gt;</code>\n"
        "<code>.silent on|off</code> <code>.type on|off</code>\n"
        "<code>.emoji on|off</code> <code>.font on|off</code>\n"
        "<code>.setrules</code> <code>.delrules</code>\n\n"
        "<b>Sudo — Group</b>\n"
        "<code>.del</code> <code>.pin</code> <code>.unpin</code>\n"
        "<code>.kick</code> <code>.ban</code> <code>.unban</code>\n"
        "<code>.mute [min]</code> <code>.unmute</code>\n"
        "<code>.settitle</code> <code>.setdesc</code>\n\n"
        "<b>Owner</b>\n"
        "<code>.raid &lt;n&gt; @user [gaali]</code>\n"
        "<code>.gcast</code> <code>.fwd</code>\n"
        "<code>.addchat</code> <code>.delchat</code> <code>.chatlist</code>\n"
        "<code>.bl</code> <code>.unbl</code> <code>.bllist</code>\n"
        "<code>.addsudo</code> <code>.delsudo</code> <code>.sudolist</code>\n"
        "<code>.setname</code> <code>.setbio</code> <code>.leave</code>\n"
        "<code>.reset</code> <code>.backup</code> <code>.restart</code>\n"
        "<code>.eval</code> <code>.exec</code> <code>.sh</code>\n\n"
        f"Max <b>{MAX_BOMB}</b> (cap 2000). <b>{len(ABUSES)}</b> gaali loaded."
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
        "👽 <b><i>𝙍𝙀𝙔𝙑𝙀𝙉 𝙋𝘼𝙋𝘼 𝘼𝘼 𝙂𝙔𝘼 𝘽𝘼𝙏𝘼𝙊 𝙆𝙄𝙎𝙆𝘼 𝙈𝘼 𝘾𝙃𝙊𝘿𝙉𝘼 𝙃𝘼𝙄</i></b>"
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
    line = f"Naam: {mention(u)}\nID: <code>{u.id}</code>\nUsername: "
    line += f"@{u.username}" if u.username else "nahi hai"
    await m.reply(line)


@dp.message(Command("chatinfo", prefix=P))
async def chatinfo(m: Message):
    count = 0
    with suppress(Exception):
        count = await bot.get_chat_member_count(m.chat.id)
    await m.reply(
        f"Chat: <code>{m.chat.id}</code>\n"
        f"Type: <b>{m.chat.type}</b>\n"
        f"Title: {html.escape(m.chat.title or '—')}\n"
        f"Members: <b>{count}</b>"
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
        f"Pool: <b>{len(ABUSES)}</b> gaali\n"
        f"Delay yahan: <b>{get_delay(m.chat.id)}s</b>"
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
    await m.reply(f"⚙️ Mode <b>{arg}</b> — delay <b>{MODES[arg]}s</b>.")


@dp.message(Command("delay", prefix=P))
@sudo_only
async def set_delay(m: Message, command: CommandObject):
    arg = (command.args or "").strip()
    try:
        val = round(float(arg), 3)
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


@dp.message(Command("font", prefix=P))
@sudo_only
async def set_font(m: Message, command: CommandObject):
    arg = (command.args or "").strip().lower()
    if arg not in ("on", "off"):
        return await m.reply(f"Abhi: <b>{'on' if flag(0, 'fancy') else 'off'}</b>\nUse: <code>.font on</code>")
    if (arg == "on") != flag(0, "fancy"):
        toggle_flag(0, "fancy")
    await m.reply(f"🔠 Fancy font <b>{arg}</b>.")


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

async def send_one(chat_id: int, text: str) -> bool:
    try:
        await bot.send_message(chat_id, text)
        return True
    except TelegramRetryAfter:
        raise
    except TelegramBadRequest:
        try:
            await bot.send_message(chat_id, text, parse_mode=None)
            return True
        except TelegramRetryAfter:
            raise
        except Exception:
            return False


async def fire(chat_id: int, count: int, target: str, custom: str | None, kind: str) -> int:
    global total_sent
    if chat_id in blacklist:
        return 0
    running[chat_id] = True
    sent = 0
    delay = get_delay(chat_id)
    try:
        for _ in range(count):
            while chat_id in paused and running.get(chat_id):
                await asyncio.sleep(0.3)
            if not running.get(chat_id):
                break
            if flag(chat_id, "typing"):
                with suppress(Exception):
                    await bot.send_chat_action(chat_id, ChatAction.TYPING)
            try:
                text = make_text(kind, target, custom)
            except Exception:
                text = f"{target} <b><i>teri maa ki chut me dum nahi hai bkl</i></b> 💦"
            ok = False
            try:
                ok = await send_one(chat_id, text)
            except TelegramRetryAfter as e:
                await asyncio.sleep(e.retry_after + 1)
                with suppress(Exception):
                    ok = await send_one(chat_id, text)
            except Exception:
                ok = False
            if ok:
                sent += 1
                total_sent += 1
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
            f"Use: <code>.{kind} 50</code> (reply / @user / naam) ya <code>.{kind} 50 @user gaali</code>"
        )

    count, rest = split_count(command.args, get_limit(m.chat.id))
    if count is None:
        return await m.reply("Count number hona chahiye.")

    target, custom = await resolve_target(m, rest)
    if not target:
        return await m.reply("Target nahi mila.")

    sent = await fire(m.chat.id, count, target, custom, kind)
    if not flag(m.chat.id, "silent"):
        with suppress(Exception):
            await m.reply(f"✅ <b>{sent}</b>/{count} pel diye. <i>{get_delay(m.chat.id)}s</i>")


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
    target, custom = await resolve_spam(m, rest)
    sent = await fire(m.chat.id, count, target, custom, "gali")
    if not flag(m.chat.id, "silent"):
        with suppress(Exception):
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
    print(f"@{me.username} chalu — {len(sudo_users)} sudo, {len(chats)} chats, {len(ABUSES)} gaali")
    await dp.start_polling(bot, allowed_updates=["message"])


if __name__ == "__main__":
    asyncio.run(main())
