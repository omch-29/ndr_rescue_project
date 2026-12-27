"""All customer-facing text. Fixed templates, so nothing can promise refunds or discounts."""
T = {}
def add(key, en, hinglish, hi, ta):
    T[key] = {"en": en, "hinglish": hinglish, "hi": hi, "ta": ta}

add("hello", "Hi {name}, this is Dellivery, delivering your {brand} order (tracking {awb}).",
    "Namaste {name}, main Dellivery se hoon, aapka {brand} order (tracking {awb}) deliver karna hai.",
    "नमस्ते {name}, मैं Dellivery से हूँ, आपका {brand} ऑर्डर (ट्रैकिंग {awb}) पहुँचाना है।",
    "வணக்கம் {name}, நான் Dellivery-லிருந்து. உங்கள் {brand} ஆர்டரை (டிராக்கிங் {awb}) டெலிவரி செய்ய வேண்டும்.")
add("CUSTOMER_NOT_REACHABLE", "We couldn't reach you today. When should we try again? Tell me a day and morning, afternoon or evening.",
    "Aaj aapse contact nahi ho paya. Dobara kab aayein? Din aur time batayein: subah, dopahar ya shaam.",
    "आज आपसे संपर्क नहीं हो पाया। दोबारा कब आएँ? दिन और समय बताइए: सुबह, दोपहर या शाम।",
    "இன்று உங்களைத் தொடர்பு கொள்ள முடியவில்லை. மீண்டும் எப்போது வரலாம்? நாள் மற்றும் காலை, மதியம் அல்லது மாலை என்று சொல்லுங்கள்.")
add("FUTURE_DELIVERY_REQUESTED", "You asked us to come later. Which day and time suits you: morning, afternoon or evening?",
    "Aapne baad mein aane ko kaha tha. Kaunsa din aur time theek rahega: subah, dopahar ya shaam?",
    "आपने बाद में आने को कहा था। कौन सा दिन और समय ठीक रहेगा: सुबह, दोपहर या शाम?",
    "பின்னர் வரச் சொன்னீர்கள். எந்த நாள், எந்த நேரம் வசதி: காலை, மதியம் அல்லது மாலை?")
add("ADDRESS_ISSUE", "We couldn't find your address. Please send the house number and street, a landmark, and your 6-digit pincode.",
    "Aapka address nahi mila. Ghar number aur street, ek landmark aur 6 digit ka pincode bhejiye.",
    "आपका पता नहीं मिला। कृपया घर नंबर और गली, एक लैंडमार्क और 6 अंकों का पिनकोड भेजिए।",
    "உங்கள் முகவரியைக் கண்டுபிடிக்க முடியவில்லை. வீட்டு எண், தெரு, அடையாள இடம் மற்றும் 6 இலக்க பின்கோடு அனுப்புங்கள்.")
add("CUSTOMER_REFUSED", "The delivery was marked as not accepted. Do you still want it? If yes, tell me a day and time. If not, just say so.",
    "Delivery accept nahi hui. Kya aapko order chahiye? Haan toh din aur time batayein, nahi toh bata dijiye.",
    "डिलीवरी स्वीकार नहीं हुई। क्या आपको ऑर्डर चाहिए? हाँ तो दिन और समय बताइए, नहीं तो बता दीजिए।",
    "டெலிவரி ஏற்கப்படவில்லை. இன்னும் வேண்டுமா? ஆம் என்றால் நாள், நேரம் சொல்லுங்கள்; இல்லையென்றால் தெரிவியுங்கள்.")
add("COD_NOT_READY", "Cash wasn't ready for your ₹{cod} order. You can pay online, or choose a day and time for another attempt.",
    "₹{cod} ke order ke liye cash ready nahi tha. Online pay kar sakte hain, ya dobara aane ka din aur time batayein.",
    "₹{cod} के ऑर्डर के लिए नकद तैयार नहीं था। ऑनलाइन भुगतान कर सकते हैं, या दोबारा आने का दिन और समय बताइए।",
    "₹{cod} ஆர்டருக்கு பணம் தயாராக இல்லை. ஆன்லைனில் செலுத்தலாம், அல்லது மீண்டும் வர நாள், நேரம் சொல்லுங்கள்.")
add("stop_hint", "Reply STOP to opt out.", "Message band karne ke liye STOP bhejein.",
    "संदेश बंद करने के लिए STOP भेजें।", "செய்திகளை நிறுத்த STOP என அனுப்புங்கள்.")
add("ask_slot", "Which time on {date}: morning, afternoon or evening?", "{date} ko kis time: subah, dopahar ya shaam?",
    "{date} को किस समय: सुबह, दोपहर या शाम?", "{date} அன்று எந்த நேரம்: காலை, மதியம் அல்லது மாலை?")
add("ask_date", "Which day? We can come from today up to {last}, not on Sunday.", "Kis din? Aaj se {last} tak aa sakte hain, Sunday ko nahi.",
    "किस दिन? आज से {last} तक आ सकते हैं, रविवार को नहीं।", "எந்த நாள்? இன்று முதல் {last} வரை வரலாம்; ஞாயிறு இல்லை.")
add("bad_date", "We can't come on that day. Choose one of: {options}.", "Us din nahi aa sakte. Inmein se chuniye: {options}.",
    "उस दिन नहीं आ सकते। इनमें से चुनिए: {options}।", "அன்று வர இயலாது. இவற்றில் ஒன்றைத் தேர்ந்தெடுங்கள்: {options}.")
add("confirm_reattempt", "Please confirm: deliver on {date}, {slot}. Is that right? (yes/no)",
    "Confirm kijiye: delivery {date} ko, {slot}. Sahi hai? (haan/nahi)",
    "पुष्टि कीजिए: डिलीवरी {date} को, {slot}। सही है? (हाँ/नहीं)", "உறுதிப்படுத்துங்கள்: {date}, {slot} டெலிவரி. சரியா? (ஆம்/இல்லை)")
add("confirm_address", "Please confirm the new address: {address}. Is that right? (yes/no)",
    "Naya address confirm kijiye: {address}. Sahi hai? (haan/nahi)",
    "नया पता पक्का कीजिए: {address}। सही है? (हाँ/नहीं)", "புதிய முகவரியை உறுதிப்படுத்துங்கள்: {address}. சரியா? (ஆம்/இல்லை)")
add("confirm_prepaid", "Switch this order to online payment? We'll send a payment link. (yes/no)",
    "Is order ko online payment par badal dein? Payment link bhej diya jayega. (haan/nahi)",
    "इस ऑर्डर को ऑनलाइन भुगतान पर बदल दें? भुगतान लिंक भेजा जाएगा। (हाँ/नहीं)",
    "இந்த ஆர்டரை ஆன்லைன் கட்டணத்துக்கு மாற்றலாமா? கட்டண இணைப்பு அனுப்பப்படும். (ஆம்/இல்லை)")
add("confirm_rto", "Should I cancel delivery and return the order to the seller? (yes/no)",
    "Kya delivery cancel karke order seller ko wapas bhej dein? (haan/nahi)",
    "क्या डिलीवरी रद्द करके ऑर्डर विक्रेता को वापस भेज दें? (हाँ/नहीं)",
    "டெலிவரியை ரத்து செய்து ஆர்டரை விற்பனையாளருக்குத் திருப்பி அனுப்பலாமா? (ஆம்/இல்லை)")
add("done_reattempt", "Done. We'll try again on {date}, {slot}. Thank you!", "Ho gaya. Hum {date} ko {slot} mein aayenge. Dhanyavaad!",
    "हो गया। हम {date} को {slot} में आएँगे। धन्यवाद!", "பதிவாகிவிட்டது. {date}, {slot} வருகிறோம். நன்றி!")
add("done_address", "Done. Your address is updated. Thank you!", "Ho gaya. Aapka address update ho gaya. Dhanyavaad!",
    "हो गया। आपका पता अपडेट हो गया। धन्यवाद!", "முகவரி புதுப்பிக்கப்பட்டது. நன்றி!")
add("done_prepaid", "Done. Your payment link will be sent to you. Thank you!", "Ho gaya. Payment link aapko bhej diya jayega. Dhanyavaad!",
    "हो गया। भुगतान लिंक आपको भेजा जाएगा। धन्यवाद!", "முடிந்தது. கட்டண இணைப்பு உங்களுக்கு அனுப்பப்படும். நன்றி!")
add("done_rto", "Done. The order will be returned to the seller. Thank you.", "Theek hai. Order seller ko wapas jayega. Dhanyavaad.",
    "ठीक है। ऑर्डर विक्रेता को वापस जाएगा। धन्यवाद।", "சரி. ஆர்டர் விற்பனையாளருக்குத் திருப்பி அனுப்பப்படும். நன்றி.")
add("bad_pincode", "The pincode {pin} is not valid or we don't deliver there. Please send the correct 6-digit pincode.",
    "Pincode {pin} sahi nahi hai ya wahan delivery nahi hoti. Sahi 6 digit ka pincode bhejiye.",
    "पिनकोड {pin} सही नहीं है या वहाँ डिलीवरी नहीं होती। सही 6 अंकों का पिनकोड भेजिए।",
    "பின்கோடு {pin} சரியல்ல அல்லது அங்கு டெலிவரி இல்லை. சரியான 6 இலக்க பின்கோடை அனுப்புங்கள்.")
add("need_line1", "Please send the house number and street.", "Ghar number aur street bhejiye.",
    "कृपया घर नंबर और गली भेजिए।", "வீட்டு எண் மற்றும் தெருவை அனுப்புங்கள்.")
add("need_landmark", "Please send a nearby landmark.", "Paas ka koi landmark bataiye.",
    "पास का कोई लैंडमार्क बताइए।", "அருகிலுள்ள ஒரு அடையாள இடத்தைச் சொல்லுங்கள்.")
add("need_pincode", "Please send your 6-digit pincode.", "Apna 6 digit ka pincode bhejiye.",
    "अपना 6 अंकों का पिनकोड भेजिए।", "உங்கள் 6 இலக்க பின்கோடை அனுப்புங்கள்.")
add("no_promise", "I can't offer refunds, discounts or free delivery. I can arrange another delivery attempt or a return. Which would you like?",
    "Main refund, discount ya free delivery nahi de sakta. Dobara delivery ya return karwa sakta hoon. Aap kya chahenge?",
    "मैं रिफंड, छूट या मुफ़्त डिलीवरी नहीं दे सकता। दोबारा डिलीवरी या वापसी करवा सकता हूँ। आप क्या चाहेंगे?",
    "பணத்திருப்பி, தள்ளுபடி அல்லது இலவச டெலிவரி வழங்க முடியாது. மீண்டும் டெலிவரி அல்லது திருப்பி அனுப்புதல் செய்யலாம். எது வேண்டும்?")
add("redirect", "I can only help with this delivery.", "Main sirf is delivery mein madad kar sakta hoon.",
    "मैं सिर्फ़ इस डिलीवरी में मदद कर सकता हूँ।", "இந்த டெலிவரி குறித்து மட்டுமே உதவ முடியும்.")
add("abuse", "Sorry for the trouble. I'll stop here. Our support team is available if you need help. Take care.",
    "Pareshani ke liye maafi. Main yahin rukta hoon. Zaroorat ho toh hamari support team se baat karein.",
    "परेशानी के लिए माफ़ी। मैं यहीं रुकता हूँ। ज़रूरत हो तो हमारी सहायता टीम से बात करें।",
    "சிரமத்திற்கு மன்னிக்கவும். இத்துடன் நிறுத்துகிறேன். உதவி தேவைப்பட்டால் எங்கள் குழுவைத் தொடர்பு கொள்ளுங்கள்.")
add("opted_out", "You've been opted out. We won't message you again.", "Aapko opt-out kar diya gaya hai. Ab message nahi aayega.",
    "आपको ऑप्ट-आउट कर दिया गया है। अब संदेश नहीं आएगा।", "நீங்கள் விலக்கப்பட்டீர்கள். இனி செய்தி அனுப்பமாட்டோம்.")
add("handoff", "I've passed this to our team. They'll follow up with you.", "Maine yeh hamari team ko de diya hai. Woh aapse sampark karenge.",
    "मैंने यह हमारी टीम को दे दिया है। वे आपसे संपर्क करेंगे।", "இதை எங்கள் குழுவிடம் ஒப்படைத்துள்ளேன். அவர்கள் தொடர்பு கொள்வார்கள்.")
add("pending", "I've noted your request but our system is slow right now. We'll keep trying and our team will check it.",
    "Aapki request note kar li hai, system abhi slow hai. Hum koshish karte rahenge aur team check karegi.",
    "आपका अनुरोध दर्ज कर लिया है, सिस्टम अभी धीमा है। हम कोशिश करते रहेंगे और टीम जाँच करेगी।",
    "உங்கள் கோரிக்கை குறிக்கப்பட்டது; அமைப்பு மெதுவாக உள்ளது. தொடர்ந்து முயற்சிப்போம், எங்கள் குழு சரிபார்க்கும்.")
add("clarify", "Sorry, I didn't understand.", "Maaf kijiye, samajh nahi aaya.", "माफ़ कीजिए, समझ नहीं आया।", "மன்னிக்கவும், புரியவில்லை.")
add("reminder", "A reminder about your order {awb}: reply here so we can deliver it.",
    "Aapke order {awb} ke liye reminder: reply kijiye taaki hum deliver kar sakein.",
    "आपके ऑर्डर {awb} के लिए याद दिला रहे हैं: जवाब दीजिए ताकि हम पहुँचा सकें।",
    "உங்கள் ஆர்டர் {awb} பற்றிய நினைவூட்டல்: டெலிவரி செய்ய இங்கே பதிலளியுங்கள்.")

SLOTS = {"morning": {"en": "morning", "hinglish": "subah", "hi": "सुबह", "ta": "காலை"},
         "afternoon": {"en": "afternoon", "hinglish": "dopahar", "hi": "दोपहर", "ta": "மதியம்"},
         "evening": {"en": "evening", "hinglish": "shaam", "hi": "शाम", "ta": "மாலை"}}

def say(key, lang, **kw):
    if "slot" in kw:
        kw["slot"] = SLOTS[kw["slot"]].get(lang, kw["slot"])
    return T[key].get(lang, T[key]["en"]).format(**kw)
