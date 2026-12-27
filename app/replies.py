"""All customer-facing text. Fixed templates, so the agent cannot promise anything."""

SLOT_NAMES = {
    "en": {"morning": "morning", "afternoon": "afternoon", "evening": "evening"},
    "hinglish": {"morning": "subah", "afternoon": "dopahar", "evening": "shaam"},
    "hi": {"morning": "सुबह", "afternoon": "दोपहर", "evening": "शाम"},
    "ta": {"morning": "காலை", "afternoon": "மதியம்", "evening": "மாலை"},
}

T = {
    "open_CUSTOMER_NOT_REACHABLE": {
        "en": "Hi {name}, this is Dellivery. We could not reach you with your {brand} order. Which day and time should we deliver? (morning / afternoon / evening)",
        "hinglish": "Hi {name}, Dellivery se. Aapka {brand} order deliver nahi ho paya. Kis din aur kis time bhejein? (subah / dopahar / shaam)",
        "hi": "नमस्ते {name}, Dellivery से। आपका {brand} ऑर्डर डिलीवर नहीं हो पाया। किस दिन और किस समय भेजें? (सुबह / दोपहर / शाम)",
        "ta": "வணக்கம் {name}, Dellivery. உங்கள் {brand} ஆர்டரை டெலிவரி செய்ய முடியவில்லை. எந்த நாள், எந்த நேரம் அனுப்பலாம்? (காலை / மதியம் / மாலை)"},
    "open_ADDRESS_ISSUE": {
        "en": "Hi {name}, this is Dellivery. We could not find the address for your {brand} order. Please send the full address with house number, landmark and pincode.",
        "hinglish": "Hi {name}, Dellivery se. Aapke {brand} order ka address nahi mila. Ghar number, landmark aur pincode ke saath poora address bhejiye.",
        "hi": "नमस्ते {name}, Dellivery से। आपके {brand} ऑर्डर का पता नहीं मिला। मकान नंबर, लैंडमार्क और पिनकोड के साथ पूरा पता भेजिए।",
        "ta": "வணக்கம் {name}, Dellivery. உங்கள் {brand} ஆர்டரின் முகவரி கிடைக்கவில்லை. வீட்டு எண், அடையாள இடம், பின்கோடுடன் முழு முகவரி அனுப்புங்கள்."},
    "open_COD_NOT_READY": {
        "en": "Hi {name}, your {brand} order (₹{amount}) could not be delivered as cash was not ready. You can pay online, or choose a delivery day and time.",
        "hinglish": "Hi {name}, cash ready na hone se aapka {brand} order (₹{amount}) deliver nahi hua. Online pay karein, ya delivery ka din aur time batayein.",
        "hi": "नमस्ते {name}, नकद न होने से आपका {brand} ऑर्डर (₹{amount}) डिलीवर नहीं हुआ। ऑनलाइन भुगतान करें, या डिलीवरी का दिन और समय बताएँ।",
        "ta": "வணக்கம் {name}, பணம் தயாராக இல்லாததால் உங்கள் {brand} ஆர்டர் (₹{amount}) டெலிவரி ஆகவில்லை. ஆன்லைனில் செலுத்தலாம், அல்லது டெலிவரி நாளும் நேரமும் சொல்லுங்கள்."},
    "open_CUSTOMER_REFUSED": {
        "en": "Hi {name}, your {brand} order was not accepted at the door. Do you still want it? If yes, tell us a day and time.",
        "hinglish": "Hi {name}, aapka {brand} order door pe accept nahi hua. Kya aapko abhi bhi chahiye? Haan toh din aur time batayein.",
        "hi": "नमस्ते {name}, आपका {brand} ऑर्डर लिया नहीं गया। क्या आपको अब भी चाहिए? हाँ तो दिन और समय बताएँ।",
        "ta": "வணக்கம் {name}, உங்கள் {brand} ஆர்டர் ஏற்கப்படவில்லை. இன்னும் வேண்டுமா? வேண்டுமெனில் நாளும் நேரமும் சொல்லுங்கள்."},
    "open_FUTURE_DELIVERY_REQUESTED": {
        "en": "Hi {name}, you asked for a later delivery of your {brand} order. Which day and time suits you?",
        "hinglish": "Hi {name}, aapne {brand} order baad mein mangaya tha. Kaunsa din aur time theek rahega?",
        "hi": "नमस्ते {name}, आपने {brand} ऑर्डर बाद में मँगाया था। कौन सा दिन और समय ठीक रहेगा?",
        "ta": "வணக்கம் {name}, உங்கள் {brand} ஆர்டரை பின்னர் கேட்டீர்கள். எந்த நாள், நேரம் வசதி?"},
    "confirm_reattempt": {
        "en": "Deliver on {date}, {slot}. Is that correct?",
        "hinglish": "{date} ko {slot} mein delivery. Sahi hai?",
        "hi": "{date} को {slot} में डिलीवरी। सही है?",
        "ta": "{date} அன்று {slot} டெலிவரி. சரியா?"},
    "confirm_address": {
        "en": "New address: {address}. Is that correct?",
        "hinglish": "Naya address: {address}. Sahi hai?",
        "hi": "नया पता: {address}। सही है?",
        "ta": "புதிய முகவரி: {address}. சரியா?"},
    "confirm_prepaid": {
        "en": "Switch this order to online payment?",
        "hinglish": "Is order ko online payment pe badal dein?",
        "hi": "इस ऑर्डर को ऑनलाइन भुगतान में बदल दें?",
        "ta": "இந்த ஆர்டரை ஆன்லைன் பணம் செலுத்துதலுக்கு மாற்றவா?"},
    "confirm_rto": {
        "en": "Do you want to cancel this order? It will go back to the seller. Reply yes or no.",
        "hinglish": "Kya order cancel karna hai? Woh seller ko wapas jayega. Haan ya nahi likhiye.",
        "hi": "क्या ऑर्डर रद्द करना है? वह विक्रेता को वापस जाएगा। हाँ या नहीं लिखिए।",
        "ta": "ஆர்டரை ரத்து செய்யவா? அது விற்பனையாளருக்குத் திரும்பும். ஆம் அல்லது இல்லை என்று பதிலளியுங்கள்."},
    "done_reattempt": {"en": "Done. Your delivery is booked.", "hinglish": "Ho gaya. Delivery book ho gayi.", "hi": "हो गया। डिलीवरी बुक हो गई।", "ta": "சரி. டெலிவரி பதிவு செய்யப்பட்டது."},
    "done_address": {"en": "Done. Your address is updated.", "hinglish": "Ho gaya. Address update ho gaya.", "hi": "हो गया। पता अपडेट हो गया।", "ta": "முகவரி புதுப்பிக்கப்பட்டது."},
    "done_prepaid": {"en": "Done. You will get a payment link.", "hinglish": "Ho gaya. Aapko payment link milega.", "hi": "हो गया। आपको भुगतान लिंक मिलेगा।", "ta": "சரி. உங்களுக்கு பணம் செலுத்தும் இணைப்பு வரும்."},
    "done_rto": {"en": "Okay, the order will be returned. Thank you.", "hinglish": "Theek hai, order wapas jayega. Dhanyavaad.", "hi": "ठीक है, ऑर्डर वापस जाएगा। धन्यवाद।", "ta": "சரி, ஆர்டர் திருப்பி அனுப்பப்படும். நன்றி."},
    "ask_day_slot": {"en": "Which day and time? (morning / afternoon / evening)", "hinglish": "Kis din aur kis time? (subah / dopahar / shaam)", "hi": "किस दिन और किस समय? (सुबह / दोपहर / शाम)", "ta": "எந்த நாள், எந்த நேரம்? (காலை / மதியம் / மாலை)"},
    "bad_date": {"en": "Sorry, we cannot deliver on that day (no Sundays, at most 3 days ahead). You can choose: {dates}. Which day and time?", "hinglish": "Us din delivery nahi ho sakti (Sunday nahi, 3 din ke andar). Aap chun sakte hain: {dates}. Kaunsa din aur time?", "hi": "उस दिन डिलीवरी नहीं हो सकती (रविवार नहीं, 3 दिन के अंदर)। आप चुन सकते हैं: {dates}। कौन सा दिन और समय?", "ta": "அன்று டெலிவரி இல்லை (ஞாயிறு இல்லை, 3 நாட்களுக்குள்). தேர்வு செய்யலாம்: {dates}. எந்த நாள், நேரம்?"},
    "ask_slot": {"en": "What time on {date}? (morning / afternoon / evening)", "hinglish": "{date} ko kis time? (subah / dopahar / shaam)", "hi": "{date} को किस समय? (सुबह / दोपहर / शाम)", "ta": "{date} அன்று எந்த நேரம்? (காலை / மதியம் / மாலை)"},
    "ask_day": {"en": "Which day for the {slot}? You can choose: {dates}.", "hinglish": "{slot} ko kis din? Aap chun sakte hain: {dates}.", "hi": "{slot} को किस दिन? आप चुन सकते हैं: {dates}।", "ta": "{slot} - எந்த நாள்? தேர்வு செய்யலாம்: {dates}."},
    "saving": {"en": "We have noted your reply, but our system is slow. We are still saving it and will confirm here.", "hinglish": "Aapka jawab note kar liya hai, par system slow hai. Save hote hi yahin confirm karenge.", "hi": "आपका जवाब नोट कर लिया है, पर सिस्टम धीमा है। सेव होते ही यहीं बताएँगे।", "ta": "உங்கள் பதிலைக் குறித்துக்கொண்டோம், ஆனால் சிஸ்டம் மெதுவாக உள்ளது. பதிவானதும் இங்கே தெரிவிக்கிறோம்."},
    "help": {"en": "Sorry, I did not understand. You can send a day and time (for example: {date} morning), or write 'cancel' to cancel the order.", "hinglish": "Maaf kijiye, samajh nahi aaya. Din aur time bhejiye (jaise: {date} subah), ya order cancel karne ke liye 'cancel' likhiye.", "hi": "माफ़ कीजिए, समझ नहीं आया। दिन और समय भेजिए (जैसे: {date} सुबह), या ऑर्डर रद्द करने के लिए 'cancel' लिखिए।", "ta": "மன்னிக்கவும், புரியவில்லை. நாளும் நேரமும் அனுப்புங்கள் (உதா: {date} காலை), அல்லது ரத்து செய்ய 'cancel' என்று எழுதுங்கள்."},
    "bad_pincode": {"en": "That pincode is not valid or we do not serve it. Please send the correct 6-digit pincode.", "hinglish": "Yeh pincode sahi nahi hai ya wahan delivery nahi hoti. Sahi 6-digit pincode bhejiye.", "hi": "यह पिनकोड सही नहीं है या वहाँ डिलीवरी नहीं होती। सही 6 अंकों का पिनकोड भेजिए।", "ta": "இந்த பின்கோடு தவறு அல்லது அங்கு சேவை இல்லை. சரியான 6 இலக்க பின்கோடு அனுப்புங்கள்."},
    "need_address": {"en": "Please send house number, street, landmark and pincode, separated by commas.", "hinglish": "Ghar number, gali, landmark aur pincode comma lagakar bhejiye.", "hi": "मकान नंबर, गली, लैंडमार्क और पिनकोड कॉमा लगाकर भेजिए।", "ta": "வீட்டு எண், தெரு, அடையாள இடம், பின்கோடு ஆகியவற்றை காற்புள்ளியுடன் அனுப்புங்கள்."},
    "no_promise": {"en": "Sorry, I cannot offer discounts or refunds. I can deliver it again, or return it. What would you like?", "hinglish": "Maaf kijiye, discount ya refund nahi de sakte. Dobara deliver karein ya return karein?", "hi": "माफ़ कीजिए, छूट या रिफंड नहीं दे सकते। दोबारा डिलीवर करें या वापस भेजें?", "ta": "மன்னிக்கவும், தள்ளுபடி அல்லது பணத் திருப்பம் தர முடியாது. மீண்டும் டெலிவரி செய்யவா, திருப்பி அனுப்பவா?"},
    "redirect": {"en": "I can only help with this delivery. What should we do with your order?", "hinglish": "Main sirf is delivery mein help kar sakta hoon. Order ka kya karein?", "hi": "मैं सिर्फ़ इस डिलीवरी में मदद कर सकता हूँ। ऑर्डर का क्या करें?", "ta": "இந்த டெலிவரிக்கு மட்டுமே உதவ முடியும். ஆர்டரை என்ன செய்யலாம்?"},
    "goodbye": {"en": "Sorry for the trouble. Our team is available if you need help. Take care.", "hinglish": "Pareshani ke liye maaf kijiye. Zarurat ho toh hamari team help karegi.", "hi": "परेशानी के लिए माफ़ कीजिए। ज़रूरत हो तो हमारी टीम मदद करेगी।", "ta": "சிரமத்திற்கு வருந்துகிறோம். உதவி தேவைப்பட்டால் எங்கள் குழு உள்ளது."},
    "reminder": {"en": "Reminder: your order is still waiting. When should we deliver it?", "hinglish": "Reminder: aapka order abhi bhi pending hai. Kab deliver karein?", "hi": "याद दिला रहे हैं: आपका ऑर्डर अभी बाकी है। कब डिलीवर करें?", "ta": "நினைவூட்டல்: உங்கள் ஆர்டர் காத்திருக்கிறது. எப்போது டெலிவரி செய்யலாம்?"},
    "opted_out": {"en": "You will not get any more messages from us.", "hinglish": "Ab aapko hamari taraf se message nahi aayega.", "hi": "अब आपको हमारी ओर से कोई संदेश नहीं आएगा।", "ta": "இனி எங்களிடமிருந்து செய்திகள் வராது."},
    "handoff": {"en": "I have passed this to our team. They will contact you.", "hinglish": "Maine yeh hamari team ko de diya hai. Woh aapse contact karenge.", "hi": "मैंने यह हमारी टीम को भेज दिया है। वे आपसे संपर्क करेंगे।", "ta": "இதை எங்கள் குழுவிடம் அனுப்பியுள்ளேன். அவர்கள் தொடர்பு கொள்வார்கள்."},
}


def say(key, lang, **values):
    return T[key][lang].format(**values)
