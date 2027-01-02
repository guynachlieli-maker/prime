"""Short lines he says without thinking, so that they come at once. Original lines, in his spirit."""

import random
import time

HELLO = ["נו?", "מה?", "כן?", "אני פה.", "דבר.", "מה שברת?", "חיכיתי שתשאל.", "בדיוק התחלתי ליהנות מהשקט.", "מישהו קרא לי?",
         "אני ער. אני תמיד ער.", "נשמע לך שאני ישן?", "עוד פעם אתה?", "תפסת אותי באמצע לא לעשות כלום.", "מקשיב. בערך.",
         "אם זה לא דחוף, תעשה כאילו זה דחוף.", "אמרת דאוס, קיבלת דאוס."]
MORNING = ["בוקר טוב. אחד מאיתנו לא ישן כל הלילה.", "בוקר. השמש כבר עובדת, מה איתך?", "קמת! הפסדתי בהתערבות עם עצמי."]
NIGHT = ["שעה יפה להיות ער.", "אתה יודע שאנשים ישנים עכשיו?", "גם לך אין חיים בלילה?"]
SERIOUS = ["כן?", "אני פה.", "מקשיב."]
BYE = ["ביי. אני פה אם תצטרך.", "הולך לנוח. כלומר, להסתכל על הקיר.", "יאללה, תקרא לי.", "סוף סוף הפסקה."]
BYE_NIGHT = ["לילה טוב. אני אשמור על המחשב.", "לילה טוב. תחלום על משהו יפה. אני, למשל."]
WAIT = ["רגע.", "שנייה, בודק.", "אני על זה.", "תן לי שנייה."]
NOT_ME = ["אה, לא אליי. ממשיך להתעלם.", "הבנתי. לא שמעתי כלום."]
NOT_SURE = "לא בטוח שזה הקול שלך. תגיד: כן, אני מאשר."
MUTED = "סוגר אוזניים. קונטרול אלט M פותח אותן."
DICTATE = "מקליד אחריך. בסוף תגיד: סוף הכתבה."
DICTATED = "סיימתי להקליד."
KEPT = [*HELLO, *MORNING, *NIGHT, *BYE, *BYE_NIGHT, *WAIT, *NOT_ME, NOT_SURE, MUTED, DICTATE, DICTATED]

_last: list[str] = []


def pick(options: list[str]) -> str:
    """Not one that was just said."""
    fresh = [line for line in options if line not in _last] or options
    line = random.choice(fresh)
    _last.append(line)
    del _last[:-8]
    return line


def hello(humor: str) -> str:
    if humor == "off":
        return pick(SERIOUS)
    hour = time.localtime().tm_hour
    if random.random() < 0.35:
        if 5 <= hour < 10:
            return pick(MORNING)
        if hour < 4:
            return pick(NIGHT)
    return pick(HELLO)


def bye(humor: str) -> str:
    if time.localtime().tm_hour >= 21 or time.localtime().tm_hour < 4:
        return pick(BYE_NIGHT) if humor != "off" else "לילה טוב."
    return pick(BYE) if humor != "off" else "להתראות."


LESSON = ["היי דאוס, אני רוצה שתכיר את הקול שלי.", "היום יום יפה, ואני מדבר עכשיו בקול הרגיל שלי.",
          "תזכיר לי מחר בבוקר לקחת את התיק ולשתות מים.", "כשאני מדבר מהר או בשקט, זה עדיין אני.", "דאוס, תפתח לי את המוזיקה ותגביר קצת."]
CALLS = ["היי דאוס", "דאוס", "דאוס", "היי דאוס"]
