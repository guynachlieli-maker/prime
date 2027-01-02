# דאוס

חלון דאוס ([deus-agent](https://github.com/dor2500/deus-agent), ללא שינוי) הוא העין, האוזניים והקול. התיקייה הזאת היא המוח: Claude Code על חשבון המשתמש, עם כל מה שמחובר אליו, מאחורי קוד מוסרי שנאכף בתוכנה.

## התקנה ב־Windows

פותחים PowerShell ומדביקים:

```powershell
irm https://raw.githubusercontent.com/guynachlieli-maker/prime/claude/magical-ptolemy-af918t/deus/install.ps1 | iex
```

הסרה: מפעילים ב־PowerShell את `& "$env:LOCALAPPDATA\DeusCore\uninstall.ps1"`.

## מה דורש "כן"

| לבד | באישור | אף פעם |
| --- | --- | --- |
| לקרוא, לחפש, לפתוח תוכנות, לכתוב קבצים, להעביר קבצים, טיוטות מייל, אירוע ביומן בלי מוזמנים | לשלוח, למחוק, לשלם, לשתף, להתקין, פקודה לא מוכרת, יותר מ־20 קבצים לסל | סיסמאות ומפתחות, מחיקת דיסק, שינוי הקוד המוסרי |

אישור תקף לפעולה אחת מדויקת. "עצור הכול" עוצר הכול. "מה עשית?" מקריא מהיומן האמיתי. "תחזיר" מבטל העברה או שינוי קובץ.

הכללים הם רשת ביטחון מפני טעויות והוראות שתולות, ולא ארגז חול.

## מבנה

- `core/core.py`: השרת המקומי שבין החלון ל־Claude. `core/policy.py`: הקוד המוסרי. `core/hands.py`: קבצים, ביטול ויומן. `core/persona.md`: האופי.
- `skills/`: תדריך בוקר, סידור קבצים, מחקר.
- הגדרות: `%LOCALAPPDATA%\DeusCore\settings.json`. שם אפשר להחליף מודל (`opus` או `sonnet`).
- בדיקות: `tests/test_core.py`, ו־`tests/live.py opus` לשיחה אמיתית. GitHub Actions מתקין ובודק על Windows בכל שינוי.
