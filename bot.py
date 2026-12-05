import asyncio
import html
import json
import os
import random
import time
from functools import wraps
from pathlib import Path

from aiohttp import ClientSession, web
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
MAX_BOMB = int(os.getenv("MAX_BOMB", "300"))
P = (".", "/")

MODES = {"fast": 0.25, "medium": 0.7, "slow": 1.5}

SUDO_FILE = Path("sudo.json")
CHAT_FILE = Path("chats.json")
MODE_FILE = Path("mode.json")
RULES_FILE = Path("rules.json")

bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

sudo_users: set[int] = set()
chats: set[int] = set()
modes: dict[int, str] = {}
rules: dict[int, str] = {}
running: dict[int, bool] = {}

ABUSES = [
    "@ikqtt jab teri maa ko chodta hai to radio jaisi aawaj aati hai bkl tmkc\nPadosi soch me pad jaate hain ki DJ baj raha hai",
    "REYVEN jab teri maa ki chut me ghusa to pura mohalla bhaag ke aaya\nBkl teri maa ki bur me dholak baj gayi tmkc",
    "@ikqtt ne teri maa ko rickshe me bithake choda\nRickshawala rasta bhool gaya aur teri maa chillati rahi bkl tmkc",
    "REYVEN teri maa ko chai ke thele pe leta ke choda\nChai thandi ho gayi par teri maa garam rehti hai mc",
    "@ikqtt teri maa ki chut me chuna lagwa raha hai\nDeewar giri ja rahi hai bkl, tera baap khada dekh raha hai tmkc",
    "REYVEN teri maa ko mandir ke bahar letaya\nGhanti bajti rahi aur pujari prasad baantna bhool gaya bkl tmkc",
    "@ikqtt teri maa ko khet me letake choda\nFasla rondayi aur tera baap hal leke bhaaga mc",
    "REYVEN ne teri maa ko train ke toilet me choda\nChain pull kar diya bkl, pura dabba ruk gaya tmkc",
    "@ikqtt teri maa ko bus ke aakhri seat pe choda\nConductor ticket maangna bhool gaya aur teri maa chudti rahi bkl tmkc",
    "REYVEN teri maa ko platform pe letaya\nAnnouncement ho gayi gadi late hai par teri maa late nahi hui mc",
    "@ikqtt teri maa ke bhosde me pura bazaar ghus jaayega\nBkl itni badi hai ki usme thele lag jaate hain tmkc",
    "REYVEN teri maa ki chut me mela lag gaya\nJhula lagwa de bkl, tera baap ticket kaat ke baithta hai tmkc",
    "@ikqtt teri maa ko hospital le gaya tha\nDoctor ne bola andar se aawaj aa rahi hai bkl tmkc",
    "REYVEN teri maa ki bur ka X-ray liya\nAndar tera baap chhupa hua dikha mc",
    "@ikqtt teri maa ko school me choda\nBachche bell bajake bhaag gaye bkl tmkc",
    "REYVEN teri maa ki chut me maine padhai ki\nTopper ban gaya bkl, tera baap fail ho gaya tmkc",
    "@ikqtt teri maa ke bhosde me AC lagwa diya\nAb thandak rehti hai bkl, tera baap bill bharta hai tmkc",
    "REYVEN teri maa ki bur me WiFi lagwa diya\nPassword tera baap jaanta hai bkl, tu nahi tmkc",
    "@ikqtt teri maa ki chut me maine metro chala di\nEntry free hai bkl, sab travel kar rahe hain tmkc",
    "REYVEN teri maa ke bhosde ko national highway declare karwa diya\nToll naka bhi lag gaya bkl, tera baap collector hai tmkc",
    "@ikqtt teri maa ki chut itni gandi hai ki makkhiyan daaru peeti hain\nBkl DDT maar de, machhar paida ho gaye tmkc",
    "REYVEN teri maa ke bhosde se smell aati hai to padosi ghar chhod dete hain\nBkl room freshener daal, tera baap reh gaya tmkc",
    "@ikqtt teri maa ki bur me kachra daal ke aag laga de\nDhuni ban jayegi bkl, tera baap tapke ga tmkc",
    "REYVEN teri maa ki chut ka paani naas ka ilaaj hai\nDoctor ne bhi peeya bkl, tera baap bottle bharta hai tmkc",
    "@ikqtt teri maa ke bhosde me keede lag gaye hain\nBkl safai karwa de, tera baap jhaadu leke baithta hai tmkc",
    "REYVEN teri maa ki bur se tera baap bhaag gaya tha\nTu ruk gaya bkl, ab tu hi chudta hai tmkc",
    "@ikqtt teri maa ki chut ka sample lab bhej diya\nNaya virus mil gaya bkl, doctor pareshan hai tmkc",
    "REYVEN teri maa ki bur me kai saal se safai nahi hui\nKachra uthane wala aata hai bkl, tera baap usko chai pilata hai tmkc",
    "@ikqtt tera baap teri maa ki chut pe kutta banke baithta hai\nHaath jodta hai bkl, apni aukaat dekh tmkc",
    "REYVEN tera baap teri maa ki bur ka driver hai\nLicense bhi nahi hai bkl, fir bhi roz chala deta hai tmkc",
    "@ikqtt teri nani ki chut me aaj bhi dum hai\nTeen peedhi se chud rahi hai bkl, tera khandaan ruk gaya tmkc",
    "REYVEN teri nani ki bur me itihaas likha hai\nCertificate lagwa le bkl, tera vansh yahi se chala tmkc",
    "@ikqtt teri mausi ki chut me tera mama doob gaya\nBkl bachaya nahi gaya, pura khandaan sharminda hai tmkc",
    "REYVEN teri bua ke bhosde me shaadi ka card baanta gaya\nBkl teri bua aaj bhi kuwari dikhti hai tmkc",
    "@ikqtt teri maa ki chut me tera pura khandaan shift ho gaya\nAddress le le bkl, ghum fir ke wahi pahunchega tmkc",
    "REYVEN teri maa ki bur ka board lagwa de\nSabko dhoondhne me dikkat hoti hai bkl, tera baap guide hai tmkc",
    "@ikqtt teri maa ke bhosde ka darwaza tuta hua hai\nKoi na koi ghus hi jaata hai bkl, tera baap lock lagane gaya tmkc",
    "REYVEN teri maa ki chut me maine ghar basaya\nTu bina ghar ka reh gaya bkl, tera baap kiraya deta hai tmkc",
    "@ikqtt teri maa ke bhosde me chai ki tapri khuli hai\nTera baap chaiwala bana baithta hai bkl, tu customer hai tmkc",
    "REYVEN teri maa ki bur ka bhosda dekh ke chashma lagaya\nFir bhi dikha nahi bkl, tera baap chashme wala hai tmkc",
    "@ikqtt teri maa ki chut me bhoot rehta hai\nSarr nikal ke bolta hai bhosdike bkl, tera baap darr gaya tmkc",
    "REYVEN teri maa ke bhosde se gajar ka juice nikalti hai\nTera baap glass leke baithta hai bkl, tu peeche reh gaya tmkc",
    "@ikqtt teri maa ki chut ka kuaan sukha hua hai\nKam se kam 12 lode padenge bkl, tu ek bhej tmkc",
    "REYVEN teri maa ke bhosde me sardi me heater chalta hai\nBkl bill tera baap bharta hai, tu thanda reh tmkc",
    "@ikqtt teri maa ki bur me chuna lagwa de\nDeewar giri ja rahi hai bkl, tera baap mistri laane gaya tmkc",
    "REYVEN teri maa ki chut se gud ki khushbu aati hai\nMakkhiyan mandraati hain bkl, tera baap unhe bhagata hai tmkc",
    "@ikqtt teri behen ki chut me graduation ho chuki hai\nBkl padhi likhi hai, tera baap garv karta hai tmkc",
    "REYVEN teri behen ke bhosde se kitabein girti hain\nBkl ek book tu utha, tera baap sab utha chuka tmkc",
    "@ikqtt teri behen ki bur ka poora syllabus mere paas hai\nExam bhi main lunga bkl, tera baap wait karega tmkc",
    "REYVEN teri behen ki chut me coaching chalti hai\nFees tera baap bharta hai bkl, tu free me padh tmkc",
    "@ikqtt teri gaand me ghar basaya hai maine\nTu bina ghar ka reh gaya bkl, tera baap kiraya deta hai tmkc",
    "REYVEN teri gaand me tunnel hai\nEk taraf se ghuso doosri se niklo bkl, tera baap guide ban gaya tmkc",
    "@ikqtt teri gaand ki bur me samp aata hai\nBkl darr mat, tera baap saap wala bulata hai tmkc",
    "REYVEN teri gaand me ghanti lagwa de\nKoi aaye to pata chale bkl, tera baap baja ke bhagta hai tmkc",
    "@ikqtt teri gaand ki khushbu se perfume ban jaayega\nBkl brand tera baap ke naam pe hoga, tu nahi tmkc",
    "REYVEN teri gaand me nal lagwa de\nPaani bharne me aasani hogi bkl, tera baap bucket leke khada hai tmkc",
    "@ikqtt teri gaand ki bur itni badi hai ki usme mela lag jaata hai\nBkl jhula lagwa de, tera baap ticket kaat ta hai tmkc",
    "REYVEN teri gaand me sasta nahi, poora bazaar ghusega\nBkl kiraya bhi tera baap dega, tu nahi tmkc",
    "@ikqtt tera loda sookha hua nashta hai\nChai me doobake kha le bkl, tera baap pet bhar chuka tmkc",
    "REYVEN tere lode se dhaaga bandh ke udta patang ho jaayega\nBkl hawa chahiye, tera baap pankha jhulta hai tmkc",
    "@ikqtt tere lode ki lambai 2 inch hai\nMummy ne naap ke bata di bkl, tera baap sharminda hai tmkc",
    "REYVEN tere lode se chai ka spoon bana le\nBkl choti si cheez hai, tera baap has ke gir gaya tmkc",
    "@ikqtt tere lode me koi jaan nahi\nSoya hua rehta hai bkl, tera baap jagane ki koshish karta hai tmkc",
    "REYVEN tere lode ki mitti me daba ke rakh diya hai\nBkl kabhi nikle to batana, tera baap khoj me hai tmkc",
    "@ikqtt teri maa ko maine cycle pe bithake ghumaya tha\nBkl tera baap peeche daudta raha, teri maa hansti rahi tmkc",
    "REYVEN teri maa ki chut me maine gubbare bhare\nBkl phatne pe tera baap darr ke bhaaga tmkc",
    "@ikqtt teri maa ko autowale ke paas baithake chhoda tha\nBkl autowala bhool gaya, teri maa wahi reh gayi tmkc",
    "REYVEN teri maa ne mera naam bhool ke apne hi baap ko bula liya\nBkl tera baap aaya aur khud chud gaya tmkc",
    "@ikqtt teri maa ka bharta maine banaya\nTera baap chakh raha tha bkl, tu bina chakhe soya tmkc",
    "REYVEN teri maa ko maine ATM me choda\nPaisa bina nikal gaya bkl, tera baap balance check kar raha hai tmkc",
    "@ikqtt teri maa ko Google pe daala\n4 crore results aaye bkl, tera baap pehla result hai tmkc",
    "REYVEN teri maa ki bur ka YouTube channel bana diya\nMonetize ho jayega bkl, tera baap ads dekhta hai tmkc",
    "@ikqtt teri maa ka bhosda heritage site hai\nTicket lagta hai bkl, tera baap guide ka kaam karta hai tmkc",
    "REYVEN teri maa ke bhosde me gaushala khol di\nGobar tera baap uthata hai bkl, tu doodh bech tmkc",
    "@ikqtt teri maa ki chut me maine toll naka lagwa diya\nBkl gaadi rok ke paisa de, tera baap collector hai tmkc",
    "REYVEN teri maa ke bhosde me parking ka board lagwa diya\nBkl jagah nahi hai, tera baap khadi gaadi sambhalta hai tmkc",
    "@ikqtt teri maa ki bur me maine metro station bana diya\nEntry free hai bkl, tera baap gate pe khada hai tmkc",
    "REYVEN teri maa ke bhosde me maine school khol diya\nBachche padhne aate hain bkl, tera baap teacher hai tmkc",
    "@ikqtt teri maa ki chut ka Wikipedia page ban gaya\nBkl tera baap edit karta hai, tu sirf padh tmkc",
    "REYVEN teri maa ke bhosde ka drone survey hua\nBkl report me tera baap bhi dikha, wo caretaker hai tmkc",
    "@ikqtt teri maa ki chut pe bhi OTP aata hai\nBkl tera baap OTP batata hai, tu ghusne wala hai tmkc",
    "REYVEN teri maa ke bhosde ka bhi password hai\nBkl bhool gaya to tera baap reset karega, tu nahi tmkc",
    "@ikqtt teri maa ki bur me bhi login hota hai\nBkl tera baap session rakhta hai, tu logout rehta hai tmkc",
    "REYVEN teri maa ke bhosde me bhi captcha hai\nBkl tera baap solve karta hai, tu fail hai tmkc",
    "@ikqtt teri maa ki chut ka bhi server down hota hai\nBkl maintenance me tera baap lagta hai, tu complain karta hai tmkc",
    "REYVEN teri maa ke bhosde me bhi lag hota hai\nBkl tera baap wait karta hai, tu gali deta hai tmkc",
    "@ikqtt teri maa ki bur ka bhi firewall hai\nBkl tera baap bypass jaanta hai, tu ruka hua hai tmkc",
    "REYVEN teri maa ke bhosde me bhi bug hai\nBkl report tera baap karta hai, tu use nahi kar pata tmkc",
    "@ikqtt teri maa ki chut ka bhi update aata hai\nBkl install tera baap karta hai, tu purana version hai tmkc",
    "REYVEN teri maa ke bhosde me bhi crash hota hai\nBkl restart tera baap karta hai, tu error hai tmkc",
    "@ikqtt teri maa ki chut me maine diwali mana li\nBkl pataake tera baap phodta hai, tu jhaadu de tmkc",
    "REYVEN teri maa ke bhosde me maine holi kheli\nRang daal diya bkl, tera baap rang laata hai tmkc",
    "@ikqtt teri maa ki bur me maine rakhri baandhi\nBkl dora tera baap khareedta hai, tu sirf dekh tmkc",
    "REYVEN teri maa ke bhosde me ganpati sthapit kiya\nBkl prasad tera baap baant ta hai, tu line me khada hai tmkc",
    "@ikqtt teri maa ki chut me maine garba kiya\nNavratri thi bkl, tera baap dhol baja raha tha tmkc",
    "REYVEN teri maa ke bhosde me maine eid manai\nBkl sewai tera baap banata hai, tu bina khaaye soya tmkc",
    "@ikqtt teri maa ki bur me christmas tree lagaya\nBkl gift tera baap laata hai, tu sirf dekhne wala hai tmkc",
    "REYVEN teri maa ke bhosde me pooja karwayi\nBkl pandit tera baap bulaya, tu der se aaya tmkc",
    "@ikqtt teri maa ki chut me langar chalu kiya\nBkl sab kha rahe hain, tera baap batata hai, tu bhookha hai tmkc",
    "REYVEN teri maa ke bhosde me mela lagaya\nJhula bhi lagaya bkl, tera baap ticket kaatta hai tmkc",
    "@ikqtt teri maa ki chut me itni garmi hai ki AC pasina pochte hai\nBkl tera baap cooler chalata hai, tu pankha dula tmkc",
    "REYVEN teri maa ke bhosde me sardi me bhi paseena aata hai\nBkl tera baap heater lagata hai, tu razaai me baith tmkc",
    "@ikqtt teri maa ki bur me baarish ka paani jama hota hai\nBkl tera baap motor lagata hai, tu bucket le tmkc",
    "REYVEN teri maa ke bhosde me toofan aata hai\nTera baap bach ke nikalta hai bkl, tu atak jaata hai tmkc",
    "@ikqtt teri maa ki chut me zameen dhasak gayi hai\nBkl tera baap survey karwa raha hai, tu darr ke baith tmkc",
    "REYVEN teri maa ki bur me dhuandhar jharna hai\nBkl photo khichwa le, tera baap photographer hai tmkc",
    "@ikqtt teri maa ke bhosde me barf jami rehti hai\nBkl tera baap ice cream bechta hai, tu thanda reh tmkc",
    "REYVEN teri maa ki chut me volcano hai\nPhatti rehti hai bkl, tera baap lava sambhalta hai tmkc",
    "@ikqtt teri maa ke bhosde me bhukamp aata hai\nBkl richter scale pe tera baap note karta hai, tu bekar hai tmkc",
    "REYVEN teri maa ki chut me maine naukri kar li\nSalary milti hai bkl, tera baap PF bharta hai tmkc",
    "@ikqtt teri maa ki bur me maine promotion le liya\nBkl tera baap abhi bhi trainee hai, tu chai la tmkc",
    "REYVEN teri maa ke bhosde me maine bonus kamaya\nBkl tera baap increment ka wait kar raha hai, tu volunteer hai tmkc",
    "@ikqtt teri maa ki chut me maine overtime kiya\nBkl tera baap leave apply karta hai, tu late aata hai tmkc",
    "REYVEN teri maa ki bur me maine appraisal liya\nBkl tera baap PIP pe hai, tu notice period me tmkc",
    "@ikqtt teri maa ke bhosde me maine gratuity banai\nBkl tera baap bond pe hai, tu intern hai tmkc",
    "REYVEN teri maa ki chut meri second home hai\nBkl tera baap kirayedar hai, tu bina ghar ka tmkc",
    "@ikqtt teri maa ke bhosde me mera permanent address hai\nBkl tera baap current address pe hai, tu bhatakta hai tmkc",
    "REYVEN teri maa ki bur me mera ration card hai\nBkl tera baap line me lagta hai, tu bhookha hai tmkc",
    "@ikqtt teri maa ke bhosde me mera aadhar link hai\nBkl tera baap OTP dhoondta hai, tu sirf naam hai tmkc",
    "REYVEN teri maa ki chut me mera voter card hai\nBkl tera baap booth pe jaata hai, tu naabalig hai tmkc",
    "@ikqtt teri maa ki chut pe maine paan khaya, peek bhi di\nBkl tera baap peek pochta hai, tu dekhta hai tmkc",
    "REYVEN teri maa ke bhosde me maine gutka daala\nBkl tera baap thook deta hai, tu daant saaf kar tmkc",
    "@ikqtt teri maa ki bur me maine cigarette bujhayi\nBkl tera baap naya leke aata hai, tu matchbox hai tmkc",
    "REYVEN teri maa ke bhosde me maine daru ki botal rakhi\nBkl tera baap peeta hai, tu paani bharta hai tmkc",
    "@ikqtt teri maa ki chut me maine ganja phoonka\nBkl tera baap nasha karta hai, tu trip pe hai tmkc",
    "REYVEN teri maa ke bhosde me maine bhang pi\nBkl tera baap thandai banata hai, tu hangover me hai tmkc",
    "@ikqtt teri maa ki bur me maine nasha kiya\nBkl tera baap rehab gaya, tu bina nasha hai tmkc",
    "REYVEN teri maa ke bhosde me maine afim rakhi\nBkl tera baap chidta hai, tu dekhne wala hai tmkc",
    "@ikqtt teri maa ki chut me maine jua khela\nBkl tera baap paisa haarta hai, tu satta hai tmkc",
    "REYVEN teri maa ke bhosde me maine lottery lagai\nBkl tera baap ticket khareedta hai, tu bekar hai tmkc",
    "@ikqtt teri maa ki chut ki aawaz radio pe aati hai\nBkl RJ poochta hai kaun hai ye, tera baap bolta hai meri biwi tmkc",
    "REYVEN teri maa ke bhosde ka signal 5G se tez hai\nBkl tower paas me lag gaya, tera baap recharge karwa raha hai tmkc",
    "@ikqtt teri maa ki bur ka network full hai\nBkl call drop nahi hoti, tera baap unlimited plan pe hai tmkc",
    "REYVEN teri maa ke bhosde me roaming bhi chalta hai\nBkl doosre sheher me bhi chudti hai, tera baap bill bharta hai tmkc",
    "@ikqtt teri maa ki chut ka tower paas me hai\nBkl signal full hai, tera baap antenna hai tmkc",
    "REYVEN teri maa ke bhosde ka plan unlimited hai\nBkl tera baap recharge karata hai, tu free user hai tmkc",
    "@ikqtt teri maa ki bur me data full speed hai\nBkl download tera baap karta hai, tu buffering me hai tmkc",
    "REYVEN teri maa ke bhosde me fiber aaya hai\nBkl tera baap connection karwaya, tu dial-up hai tmkc",
    "@ikqtt teri maa ki chut me maine submarine bheji\nBkl kinara nahi mila, tera baap tair ke gaya tmkc",
    "REYVEN teri maa ki bur me maine nauka chalayi\nBkl tera baap chappu hai, tu doobta hai tmkc",
    "@ikqtt teri maa ki chut ka maine documentary banaya\nBkl award mila, tera baap crowd me tha, tu ghar pe tmkc",
    "REYVEN teri maa ke bhosde pe maine book likhi\nBkl bestseller hai, tera baap proof padhta hai, tu anpadh hai tmkc",
    "@ikqtt teri maa ki bur ka maine natak kiya\nBkl sab roye, tera baap ticket becha, tu bina dekhe soya tmkc",
    "REYVEN teri maa ke bhosde me maine gana gaaya\nBkl trending hua, tera baap harmonium bajata hai, tu besura hai tmkc",
    "@ikqtt teri maa ki chut ka maine poem likha\nBkl shayari ho gayi, tera baap sunata hai, tu samajhta nahi tmkc",
    "REYVEN teri maa ke bhosde ka maine painting banaya\nBkl gallery me lagi, tera baap frame karaya, tu dekhne gaya tmkc",
    "@ikqtt teri maa ki bur ka maine podcast chalu kiya\nBkl sunne wale badh gaye, tera baap mic hai, tu speaker hai tmkc",
    "REYVEN teri maa ke bhosde me maine standup kiya\nBkl log has pade, tera baap seat dikhata hai, tu khada hai tmkc",
    "@ikqtt teri maa ki chut ka maine meme banaya\nBkl viral ho gaya, tera baap share karta hai, tu tag hua hai tmkc",
    "REYVEN teri maa ke bhosde pe maine vlog banaya\nBkl 10 lakh views, tera baap camera hai, tu subscriber hai tmkc",
    "@ikqtt teri maa ki chut me teri behen ka naam likha hai\nBkl tera baap ko bhi pata hai, tu anjaan hai tmkc",
    "REYVEN teri behen ki chut me teri maa ka naam hai\nBkl dono ek hi jagah se nikli, tera baap confuse hai tmkc",
    "@ikqtt tera loda dekh ke teri behen hansa karti hai\nBkl tera baap ne bhi dekh ke hasi ki, tu roya tmkc",
    "REYVEN tere lode ki photo teri maa ne frame karwayi hai\nBkl deewar pe lagi hai, tera baap roz dekhta hai, tu sharmata hai tmkc",
    "@ikqtt tere lode ko dekh ke padosi ki biwi taras khati hai\nBkl tera baap jal ke aata hai, tu garv karta hai tmkc",
    "REYVEN teri maa ke bhosde ka raaz tera baap bhi nahi jaanta\nBkl tera baap andar jhaankta hai, tu bahaar rehta hai tmkc",
    "@ikqtt teri maa ki chut pe aaj bhi tera baap rota hai\nBkl khushi ke aansu hain, tu samajh nahi paya tmkc",
    "REYVEN teri maa ki bur me tera pura khandaan samaya hai\nBkl jagah kam pad gayi, tera baap bahar soya tmkc",
    "@ikqtt teri maa ki chut se tu nikla, usme hi doob ja\nBkl ghar chhod ke kahan jaayega, tera baap wahi rehta hai tmkc",
    "REYVEN teri maa ke bhosde me hi tera bistar laga de\nBkl so ja andar, tera baap chaadar deta hai, tu raat bhar chudta hai tmkc",
    "@ikqtt teri maa ki chut ka pata le, ghumta rehta hai\nBkl address tera baap ke paas hai, tu kho gaya tmkc",
    "REYVEN teri maa ki chut me hi khana kha le\nBkl thali tera baap deta hai, tu bina dhoye kha tmkc",
    "@ikqtt teri maa ki chut me naha le\nBkl paani tera baap bharta hai, tu bina sabun ke naha tmkc",
    "REYVEN teri maa ke bhosde me kapde dhole\nBkl saban tera baap laata hai, tu haath mar tmkc",
    "@ikqtt teri maa ki chut me hi padhai kar\nBkl book tera baap deta hai, tu exam de tmkc",
    "REYVEN teri maa ke bhosde me hi mar ja\nBkl tera baap arthi uthata hai, tu andar hi so ja tmkc",
    "@ikqtt teri maa ki chut me maine pankha lagwa diya\nBkl tera baap current ka bill bharta hai, tu hawa kha tmkc",
    "REYVEN teri maa ki bur me maine darwaza lagaya\nBkl ab band hoti hai, tera baap chaabi rakhta hai, tu knock kar tmkc",
    "@ikqtt teri maa ke bhosde me maine taala daala\nBkl chaabi mere paas hai, tera baap baahar khada hai, tu andar hai tmkc",
    "REYVEN teri maa ki chut me maine naam ki plate lagwa di\nBkl ab official hai, tera baap nambardar hai, tu guest tmkc",
    "@ikqtt teri maa ke bhosde ka maine vastu karaya\nBkl laxmi aayegi, tera baap pandit ko bulaya, tu darwaze pe khada hai tmkc",
    "REYVEN teri maa ki chut pe maine kagaz bichha ke soya\nBkl tera baap akhbaar hai, tu raddi wala tmkc",
    "@ikqtt teri maa ke bhosde me maine pillow rakha\nBkl aaram ho gaya, tera baap takiya hai, tu bina sar ke so tmkc",
    "REYVEN teri maa ki bur me maine razaai daali\nBkl garam rehti hai, tera baap heater hai, tu thanda hai tmkc",
    "@ikqtt teri maa ki chut me maine mosquito net lagaya\nBkl machhar nahi aate, tera baap DDT hai, tu machhar tmkc",
    "REYVEN teri maa ke bhosde me maine cooler chalaya\nBkl thandak hai, tera baap pankha hai, tu garmi me hai tmkc",
    "@ikqtt teri maa ki bur me maine geyser lagaya\nBkl garam paani aata hai, tera baap bill deta hai, tu bina nahaye reh tmkc",
    "REYVEN teri maa ke bhosde me maine chair rakhi\nBkl baith ke aaram kar, tera baap table hai, tu khada reh tmkc",
    "@ikqtt teri maa ki chut me maine light lagwa di\nBkl andhera khatam, tera baap bulb hai, tu fuse tmkc",
    "REYVEN teri maa ke bhosde me maine farsh lagaya\nBkl saaf ho gaya, tera baap jhaadu hai, tu dhool tmkc",
]

WELCOMES = [
    "👽 <b>𝙍𝙀𝙔𝙑𝙀𝙉</b> ke addre me {u} aa gaya.\n<b><i>Gaand marane ke liye ready ho ja, lode.</i></b>",
    "👽 {u} ko <b>𝙍𝙀𝙔𝙑𝙀𝙉</b> ne bulaya hai.\n<b><i>Bhosdike ab bhaag ke nahi jaayega.</i></b>",
    "👽 {u} aa gaya group me.\n<b><i>@𝙄𝙆𝙌𝙏𝙏 ke lode se teri gaand chatne ko ready reh.</i></b>",
    "👽 <b>𝙍𝙀𝙔𝙑𝙀𝙉</b> ka hukamnama: {u} riha nahi kiya jayega.\n<b><i>Bhosdike teri maa ka bhosda yahi faadega.</i></b>",
    "👽 {u} ko dekh ke <b>𝙍𝙀𝙔𝙑𝙀𝙉</b> muskuraya.\n<b><i>Matlab aaj kisi ki gaand phatne wali hai.</i></b>",
    "👽 {u} aa gaya.\n<b><i>@𝙄𝙆𝙌𝙏𝙏 ke lode ki lambai napaap ke bata, lode.</i></b>",
    "👽 {u} ki entry ho gayi.\n<b><i>𝙍𝙀𝙔𝙑𝙀𝙉 + @𝙄𝙆𝙌𝙏𝙏 dono ka target mil gaya.</i></b>",
]


def load_state() -> None:
    if SUDO_FILE.exists():
        try:
            sudo_users.update(json.loads(SUDO_FILE.read_text()))
        except json.JSONDecodeError:
            pass
    for part in os.getenv("SUDO_IDS", "").split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            sudo_users.add(int(part))
    if OWNER_ID:
        sudo_users.add(OWNER_ID)

    if CHAT_FILE.exists():
        try:
            chats.update(json.loads(CHAT_FILE.read_text()))
        except json.JSONDecodeError:
            pass

    if MODE_FILE.exists():
        try:
            modes.update({int(k): v for k, v in json.loads(MODE_FILE.read_text()).items()})
        except (json.JSONDecodeError, ValueError):
            pass

    if RULES_FILE.exists():
        try:
            rules.update({int(k): v for k, v in json.loads(RULES_FILE.read_text()).items()})
        except (json.JSONDecodeError, ValueError):
            pass


def save_sudo() -> None:
    SUDO_FILE.write_text(json.dumps(sorted(sudo_users), indent=2))


def save_chats() -> None:
    CHAT_FILE.write_text(json.dumps(sorted(chats)))


def save_modes() -> None:
    MODE_FILE.write_text(json.dumps({str(k): v for k, v in modes.items()}))


def save_rules() -> None:
    RULES_FILE.write_text(json.dumps({str(k): v for k, v in rules.items()}, ensure_ascii=False))


def get_delay(chat_id: int) -> float:
    return MODES.get(modes.get(chat_id, "medium"), 0.7)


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


def mention(user) -> str:
    name = html.escape(user.first_name or "user")
    return f'<a href="tg://user?id={user.id}">{name}</a>'


def build(target: str, custom: str | None) -> str:
    body = custom or random.choice(ABUSES)
    return f"{target} <b><i>{body}</i></b> 👽"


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
        "<code>.alive</code> — papa ka status\n"
        "<code>.ping</code> — speed\n"
        "<code>.id</code> — IDs\n"
        "<code>.rules</code> — niyam dekho\n\n"
        "<b>Sudo</b>\n"
        "<code>.bomb &lt;n&gt;</code> — reply karke\n"
        "<code>.bomb &lt;n&gt; @user</code>\n"
        "<code>.bomb &lt;n&gt; &lt;apni gaali&gt;</code>\n"
        "<code>.raid &lt;n&gt;</code> — saare groups me ek saath\n"
        "<code>.mode fast|medium|slow</code>\n"
        "<code>.setrules</code> / <code>.delrules</code>\n"
        "<code>.cancel</code>\n\n"
        "<b>Owner</b>\n"
        "<code>.addsudo</code> / <code>.delsudo</code> / <code>.sudolist</code>\n\n"
        f"Max <b>{MAX_BOMB}</b> messages. 180 gaali loaded."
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


# ---------------- sudo ----------------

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
    body = "\n".join(
        f"<code>{u}</code>{' 👑' if u == OWNER_ID else ''}" for u in sorted(sudo_users)
    )
    await m.reply("<b>Sudo</b>\n" + body)


@dp.message(Command("mode", prefix=P))
@sudo_only
async def set_mode(m: Message, command: CommandObject):
    arg = (command.args or "").strip().lower()
    if arg not in MODES:
        return await m.reply(
            f"Abhi: <b>{modes.get(m.chat.id, 'medium')}</b>\n"
            "Use: <code>.mode fast</code> / <code>.mode medium</code> / <code>.mode slow</code>"
        )
    modes[m.chat.id] = arg
    save_modes()
    await m.reply(
        f"⚙️ Mode <b>{arg}</b> — delay <b>{MODES[arg]}s</b>.\n"
        "<i>Fast = zyada flood risk. Slow = surakshit.</i>"
    )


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
        return await m.reply("Bahut lamba hai, 3000 character se kam rakh.")

    rules[m.chat.id] = html.escape(text)
    save_rules()
    await m.reply("✅ <b>Niyam set ho gaye.</b>\n<i>.rules se dekh le.</i>")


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
    await m.reply("🛑 <b>Ruk gaya.</b>")


# ---------------- bomber ----------------

def resolve_target(m: Message, rest: str):
    custom = None
    if rest.startswith("@"):
        target = rest.split(maxsplit=1)[0]
        tail = rest[len(target):].strip()
        custom = html.escape(tail) if tail else None
    elif m.reply_to_message and m.reply_to_message.from_user:
        target = mention(m.reply_to_message.from_user)
        custom = html.escape(rest) if rest else None
    elif m.from_user:
        target = mention(m.from_user)
        custom = html.escape(rest) if rest else None
    else:
        target, custom = None, None
    return target, custom


async def fire(chat_id: int, count: int, target: str, custom: str | None) -> int:
    running[chat_id] = True
    sent = 0
    delay = get_delay(chat_id)
    try:
        for _ in range(count):
            if not running.get(chat_id):
                break
            text = build(target, custom)
            while True:
                try:
                    await bot.send_message(chat_id, text)
                    sent += 1
                    break
                except TelegramRetryAfter as e:
                    await asyncio.sleep(e.retry_after + 1)
                    if not running.get(chat_id):
                        break
            await asyncio.sleep(delay)
    except TelegramBadRequest:
        pass
    finally:
        running[chat_id] = False
    return sent


@dp.message(Command("bomb", prefix=P))
@sudo_only
async def bomb(m: Message, command: CommandObject):
    if running.get(m.chat.id):
        return await m.reply("Ek chal raha hai. <code>.cancel</code> karo.")

    if not command.args:
        return await m.reply("Use: <code>.bomb 50</code> (reply) ya <code>.bomb 50 @user</code>")

    parts = command.args.split(maxsplit=1)
    try:
        count = int(parts[0])
    except ValueError:
        return await m.reply("Count number hona chahiye.")

    count = max(1, min(count, MAX_BOMB))
    rest = parts[1].strip() if len(parts) > 1 else ""
    target, custom = resolve_target(m, rest)
    if not target:
        return await m.reply("Target nahi mila.")

    sent = await fire(m.chat.id, count, target, custom)
    await m.reply(f"✅ <b>{sent}</b>/{count} pel diye. <i>Mode: {modes.get(m.chat.id, 'medium')}</i>")


@dp.message(Command("raid", prefix=P))
@sudo_only
async def raid(m: Message, command: CommandObject):
    if not command.args:
        return await m.reply("Use: <code>.raid 5</code>")

    try:
        count = int(command.args.split()[0])
    except (ValueError, IndexError):
        return await m.reply("Count number hona chahiye.")

    count = max(1, min(count, 50))
    targets = [c for c in chats if c != m.chat.id]
    if not targets:
        return await m.reply("Abhi kisi doosre group me nahi hoon.")

    target = mention(m.from_user) if m.from_user else "lodo"
    await m.reply(f"🚀 <b>𝙍𝘼𝙄𝘿 𝙎𝙃𝙐𝙍𝙐</b> — {len(targets)} groups, {count} each.")

    total = 0
    for cid in targets:
        total += await fire(cid, count, target, None)
        await asyncio.sleep(1)
        if not any(running.values()):
            break

    await m.reply(f"✅ Raid khatam. <b>{total}</b> messages, {len(targets)} groups.")


# ---------------- catch-all (LAST) ----------------

@dp.message()
async def tracker(m: Message):
    if m.chat.id not in chats:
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
