# تحلیل ایستای EmwatMethods.bpl بر پایه فایل Strings

**تاریخ ثبت:** 2026-11-29  
**منبع:** فایل ارسالی کاربر `EmwatMethods-Strings.txt`  
**اندازه فایل ارسالی:** 5,769,506 بایت  
**نوع بررسی:** تحلیل ایستای رشته‌ها (static strings analysis)

## 1. هدف و محدودیت اعتبار شواهد

این سند رشته‌های قابل‌مشاهده در dump فایل `EmwatMethods.bpl` را به‌صورت موضوعی دسته‌بندی می‌کند تا دامنه قراردادهای نسخه Windows و کارهای لازم برای بازسازی بومی Linux روشن‌تر شود.

این خروجی **trace اجرای برنامه، فهرست قطعی متدهای فراخوانی‌شده، schema کامل XML یا اثبات عملکرد یک قابلیت نیست**. رشته ممکن است متعلق به کد استفاده‌نشده، مسیر خطا، کتابخانه ثالث، فرم یا مسیر اجرایی خاص باشد. نام یک متد نیز به‌تنهایی ترتیب فراخوانی، نوع داده، پارامترها یا semantics آن را ثابت نمی‌کند.

در این سند:
- «رشته مشاهده‌شده» یعنی متن آن در فایل استخراج‌شده دیده شده است.
- «استنباط محتاطانه» یعنی گروه‌بندی مفهومی بر پایه نام رشته‌ها.
- «نیازمند تأیید runtime» یعنی باید با درخواست/پاسخ واقعی، trace کنترل‌شده یا تحلیل کد اجرایی تأیید شود.
- هیچ موردی صرفاً بر پایه این dump به‌عنوان قابلیت پیاده‌سازی‌شده در نسخه Linux علامت‌گذاری نمی‌شود.

## 2. نمای کلی زیرسیستم‌های قابل مشاهده

رشته‌ها نشان می‌دهند این BPL فقط به بازکردن Word محدود نیست و دست‌کم سرنخ‌هایی از حوزه‌های زیر دارد:

1. قرارداد XML و پاسخ‌دهی متدها
2. بازکردن، آماده‌سازی، ویرایش و بستن سند Office
3. نگاشت فیلدها و twin fields در سند
4. ویرایش تصویر و افزودن تصویر به سند
5. امضا و اطلاعات تعبیه‌شده در تصویر
6. تولید و ذخیره TIFF چندصفحه‌ای
7. اسکن و دریافت صفحه/سند
8. چاپ سند و گزینه‌های چاپ سازمانی
9. تنظیمات و پیکربندی Word

این فهرست «دامنه‌های مشاهده‌شده در رشته‌ها» است، نه تأیید تکمیل یا حتی فعال‌بودن همه آن‌ها در هر سناریوی اجرایی.

## 3. قرارداد XML و شکل پاسخ‌ها

### 3.1 نام‌های ساختاری مشاهده‌شده

- `IXMLEmwatType`
- `IXMLMethodType`
- `IXMLParamType`

این نام‌ها با یک ساختار XML شامل ریشه EMWAT، متد و پارامتر سازگارند. وجودشان با parser محافظه‌کار موجود در پل Linux هم‌راستاست، اما این dump به‌تنهایی schema کامل، namespaceها، cardinality، ترتیب مجاز عناصر یا قواعد escaping را مشخص نمی‌کند.

### 3.2 فیلدها و کلیدهای پاسخ مشاهده‌شده

- `response`
- `status`
- `success`
- `errorCode`
- `version`
- `response-Global`
- `response-word`
- `response-ImageEdition`
- `Response-Excel`
- `return-types`
- `mimetype`
- `encryption`
- `application/msword`
- `base64`

این نام‌ها سرنخ‌هایی از پاسخ‌های عمومی و پاسخ‌های حوزه‌ای هستند. هنوز معلوم نیست کدام کلیدها در همه پاسخ‌ها اجباری‌اند، مقدارهای مجاز status چیست، آیا casing اهمیت دارد، و داده base64 دقیقاً در کدام گره/فیلد قرار می‌گیرد.

### 3.3 شناسه‌های خطای مشاهده‌شده

| شناسه | متن رشته‌ای مشاهده‌شده | تفسیر اولیه |
|---|---|---|
| `Err_20001` | Request XML invalid | درخواست XML نامعتبر |
| `Err_20002` | Request Doc empty | سند/محتوای درخواست خالی |
| `Err_20003` | Error on connect to MS-Word | خطا در اتصال به MS Word |
| `Err_20004` | Cannot open document | بازکردن سند ناموفق |
| `Err_20005` | Error on insert sign to Word document | خطا در درج امضا |
| `Err_20006` | Twin fields missing | twin fieldهای مورد انتظار یافت نشدند |
| `Err_20007` | Temp path not found | مسیر موقت پیدا نشد |

متن‌ها عیناً به‌عنوان سرنخ ثبت شده‌اند؛ نگاشت آن‌ها به HTTP status، پاسخ XML یا رفتار UI هنوز نیازمند trace است.

## 4. چرخه عمر سند و Office

### 4.1 رشته‌ها و نام‌های مشاهده‌شده

- `OpenDoc`
- `LoadDocument`
- `PrepareDocument`
- `DocumentOpen`
- `word-document`
- `ConfigXML`
- `ConnectToWord`
- `connecting to Ole Word Engine`
- `Word.Visible`
- `Word App Activated`
- `WordApp window state`
- `AutoSave`
- `WordWorkWait`
- `QuitWord`
- `letterId`
- پسوند `.easd`

### 4.2 برداشت محتاطانه

نام‌ها با یک مسیر مبتنی بر Office Automation/OLE سازگارند: اتصال به Word، آماده‌سازی و بازکردن سند، فعال‌سازی پنجره، انتظار برای کاربر و سپس خاتمه یا خروج از Word. رشته‌های `AutoSave` و `.easd` نیز سرنخ‌هایی از ذخیره‌سازی/بازیابی جانبی هستند.

این dump ثابت نمی‌کند ترتیب دقیق این عملیات چیست یا `AutoSave` در چه رویدادی اجرا می‌شود. برای رفتار Save/Discard/Cancel و بازگرداندن سند باید به مستندات چرخه عمر Word و شواهد runtime موجود رجوع شود؛ این سند جایگزین آن تحلیل‌ها نیست.

### 4.3 پیامد برای پیاده‌سازی Linux

- COM/OLE نباید در نسخه Linux بازتولید لفظی شود؛ باید قرارداد مشاهده‌پذیر آن به adapter بومی LibreOffice UNO نگاشت شود.
- بازکردن، آماده‌سازی، نمایش، تغییر، ذخیره، بستن و خروجی نهایی باید به‌صورت عملیات مجزا و قابل‌آزمون مدل شوند.
- رفتار نهایی سند باید از دید Almas و bridge سنجیده شود، نه صرفاً از موفقیت بازشدن Writer.
- فرمت ورودی/خروجی، metadata و پاسخ به حالت‌های لغو هنوز باید از traceهای واقعی استخراج شوند.

## 5. فیلدهای Word و تصاویر/امضا

### 5.1 رشته‌های مشاهده‌شده

- `FillMSWFields`
- `SignsArea`
- `Twin fields` / `Twin fields missing`
- `signText`
- `Signs has embed info`
- `ValidateImage`
- `AddImageToDoc`
- `AddImagesToDoc`
- `GetImagesFromXML`
- `CreateImageFile`
- `GetCaptionItems`
- `GetImageResolution`
- `EmbedTextToImage`
- `FillImageField`
- `FillPrintDocFields`
- `GetDocFieldName`
- `AddXmlWordConfigFieldsToDic`

### 5.2 برداشت محتاطانه

این نام‌ها به مسیرهای پرکردن فیلدهای سند، یافتن/اعتبارسنجی تصویر، درج تصویر و متن امضا، استخراج تصاویر از XML و احتمالاً metadata یا caption اشاره دارند. وجود `SignsArea` و `signText` نشان می‌دهد حوزه امضا فقط یک تصویر ساده نیست؛ بااین‌حال ساختار داده، روش رمزگذاری و معنای اطلاعات embedشده از این نام‌ها مشخص نمی‌شود.

### 5.3 مواردی که باید جداگانه مشخص شوند

- قرارداد دقیق شناسه فیلد و twin field
- ترتیب اعمال متن، تصویر و امضا
- فرمت و encoding محتوای تصویر
- اندازه، DPI، چرخش، caption و موقعیت تصویر
- معنای داده‌های embedded در امضا
- قواعد اعتبارسنجی و پاسخ خطا
- نگاشت Word fields به Writer bookmarks, fields, frames و custom properties

از آنجا که پروژه پیش‌تر تحلیل‌های مستقل Word fields، فرم‌های تصویر و وابستگی‌های ImageGear را دارد، این سند صرفاً ارتباط رشته‌های BPL با آن مسیرهای تحقیق را ثبت می‌کند؛ نباید از این رشته‌ها نتیجه گرفت که نگاشت ۱۸۰ فیلد یا درج امضای بومی کامل شده است.

## 6. ویرایش تصویر و پاسخ ImageEdition

### 6.1 نام‌ها و کلیدهای مشاهده‌شده

- `EditImages`
- `SaveEditedImages`
- `LoadImageToGearHandle`
- `GetImagePageNumber`
- `GearErrorHandling`
- `response-ImageEdition`
- `edited-image`
- `imageName`
- `encoding`
- `config`
- `movalbe`
- `addable`
- `removable`
- `isLightPenActive`
- `output`
- `printable`

نکته: رشته `movalbe` با همین املای غیرمعمول در dump دیده شده است. نباید بدون مشاهده XML واقعی آن را به `movable` اصلاح کرد؛ ممکن است typo در قرارداد اصلی یا صرفاً نام داخلی باشد.

### 6.2 برداشت محتاطانه

این گروه با یک قابلیت ویرایش تصویر و پاسخ/پیکربندی مرتبط با آن سازگار است. کلیدهای booleanمانند احتمالاً وضعیت مجازبودن برخی عملیات یا ویژگی‌های UI را نشان می‌دهند، اما نوع دقیق، مقدار پیش‌فرض، محل قرارگیری و معنای هر کلید باید با نمونه request/response واقعی تعیین شود.

### 6.3 موارد باز

- ساختار کامل `response-ImageEdition`
- تفاوت `config` ورودی و خروجی
- encoding واقعی `edited-image`
- آیا چند تصویر/صفحه در یک پاسخ ممکن است
- semantics دقیق `movalbe`, `addable`, `removable`, `isLightPenActive`, `output`, `printable`
- نحوه ذخیره و بازگرداندن تصویر و ترتیب صفحات

## 7. TIFF و مدیریت صفحات تصویر

رشته‌های زیر مشاهده شده‌اند:

- `Save_Tiff_MultyPages`
- `CreateTiff.TiffOut`
- `Tiffout function called`
- `Tiffout function succeed`
- `GetImagePageNumber`
- `CreateImageFile`

این نام‌ها سرنخ وجود مسیر تولید/ذخیره TIFF و پشتیبانی از چند صفحه‌اند. موفقیت یک مسیر در dump strings اثبات اجرای موفق آن در runtime نیست. باید نوع compression، عمق رنگ، ابعاد، ترتیب صفحات، metadata و محدودیت اندازه با فایل‌های نمونه بی‌خطر آزمایش شوند.

## 8. اسکن

### 8.1 رشته‌های مشاهده‌شده

- `no path to scan file`
- `Cannot communicate with scanner`
- `Gam Scanner`
- `SCAN: NextPage Requested`
- `SCAN: NewDocument`
- `<ScanDoc HasError>`

### 8.2 برداشت محتاطانه

این نام‌ها با یک مسیر اسکن مبتنی بر درخواست صفحه بعدی و شروع سند جدید سازگارند و وجود خطاهای مسیر فایل و ارتباط با اسکنر را نشان می‌دهند. رشته‌ها مشخص نمی‌کنند از TWAIN، WIA، SANE یا API دیگری استفاده شده است؛ همچنین ADF، duplex، feeder، cancellation و multi-frame را اثبات نمی‌کنند.

### 8.3 پیامد برای Linux

SANE مسیر بومی فعلی پروژه است، اما سازگاری آن با قرارداد GAM باید با تست سخت‌افزار واقعی و نمونه‌های چندصفحه‌ای تأیید شود. پشتیبانی از یک فریم Gray/RGB نباید به‌عنوان معادل کامل قابلیت اسکن Windows معرفی شود.

## 9. چاپ و چاپ سازمانی

### 9.1 رشته‌های مشاهده‌شده

- `PrintWordDoc`
- `GamPrint`
- `PrintWithGamPrintOptions`
- `active printer`
- `print-app`
- `recipients`
- `CC`
- `archive`
- `selected print jobs`
- `department`
- `GAMPrinterSetup.exe`
- `printerredirection enable=0`
- `GAM Virtual Printer`

### 9.2 برداشت محتاطانه

این گروه نشان می‌دهد چاپ ممکن است شامل گزینه‌های اختصاصی GAM، انتخاب چاپگر، گیرندگان/رونوشت، بایگانی، واحد سازمانی و چند job باشد. بنابراین چاپ را نباید به «ارسال ساده یک سند به CUPS» تقلیل داد.

### 9.3 موارد باز

- ساختار XML گزینه‌های چاپ
- معنای `printerredirection enable=0`
- ارتباط چاپگر مجازی با تولید فایل یا spool
- قرارداد چند job و ترتیب آن‌ها
- انتقال recipients/CC/archive/department
- فرمت و محل دریافت خروجی
- جایگزینی دقیق قابلیت‌های اختصاصی با CUPS یا backend بومی دیگر

وجود نام نصب‌کننده یا چاپگر مجازی، نصب موفق یا کارکرد چاپ را ثابت نمی‌کند.

## 10. Excel

رشته `Response-Excel` به‌همراه کلیدهای `return-types`, `mimetype` و `encryption` مشاهده شده‌اند. این‌ها سرنخ پاسخ حوزه Excel هستند؛ در این بررسی شواهد کافی برای فهرست متدها، schema یا چرخه عمر Excel استخراج نشده است. این حوزه باید در مرحله بعد با جست‌وجوی متمرکز و نمونه‌های runtime بررسی شود و نباید از نام پاسخ، پشتیبانی کامل Excel استنباط شود.

## 11. ماتریس ردیابی اولیه

| حوزه | شواهد رشته‌ای | سطح اطمینان درباره وجود سرنخ | وضعیت سازگاری Linux |
|---|---|---|---|
| XML envelope | `IXMLEmwatType`, `IXMLMethodType`, `IXMLParamType` | بالا | parser پایه موجود؛ schema کامل باز |
| پاسخ عمومی/Word | `response`, `response-word`, `status`, `errorCode` | بالا | قرارداد کامل پاسخ باز |
| چرخه Word | `OpenDoc`, `ConnectToWord`, `DocumentOpen`, `QuitWord` | بالا | adapter UNO وجود دارد؛ تطبیق رفتار کامل باز |
| فیلدها و twin fields | `FillMSWFields`, `Twin fields`, `GetDocFieldName` | بالا | نگاشت کامل قالب/فیلد باز |
| تصویر و امضا | `EditImages`, `AddImageToDoc`, `signText` | بالا | end-to-end بومی اثبات نشده |
| TIFF چندصفحه‌ای | `Save_Tiff_MultyPages`, `CreateTiff.TiffOut` | بالا | تطبیق فرمت و صفحات باز |
| اسکن | `SCAN: NextPage Requested`, `SCAN: NewDocument` | بالا | SANE موجود؛ parity سخت‌افزاری باز |
| چاپ | `GamPrint`, `PrintWithGamPrintOptions` | بالا | قرارداد GAM و چاپ واقعی باز |
| Excel | `Response-Excel` | متوسط | تحلیل اختصاصی لازم |

«بالا» در این جدول فقط به اطمینان از مشاهده رشته‌ها و دسته‌بندی آن‌ها اشاره دارد، نه به اجرای قابلیت در محصول.

## 12. برنامه استخراج شواهد بعدی

اولویت‌ها برای تبدیل این تحلیل ایستا به specification قابل‌پیاده‌سازی:

1. **XML و dispatch:** ثبت request/response بی‌خطر از هر سناریو، شامل method class، نام پارامترها، نوع محتوا، encoding و status؛ بدون Cookie، token یا متن محرمانه نامه.
2. **OpenDoc و چرخه عمر:** هم‌بسته‌سازی رشته‌های BPL با trace runtime و مستندات Word lifecycle موجود؛ تعیین ورودی، خروجی، close، Save/Discard/Cancel و زمان بازگشت پاسخ.
3. **فیلدها و امضا:** استخراج نمونه anonymized از قالب و metadata فیلدها؛ مشخص‌کردن قواعد twin و sign payload.
4. **ImageEdition/TIFF:** ثبت XML نمونه و فایل تصویری ساختگی/بی‌خطر؛ تعیین کلیدها، encoding، چندصفحه‌ای و خطاها.
5. **Scanner:** trace درخواست‌های NewDocument/NextPage و آزمون سخت‌افزار SANE با ADF/duplex در صورت وجود.
6. **Printing:** ثبت ساختار گزینه‌ها و خروجی چاپ در محیط آزمایشی؛ جداسازی داده‌های سازمانی از قرارداد فنی.
7. **Excel:** جست‌وجوی متمرکز رشته‌ها و شناسایی متدها و فرمت‌های ورودی/خروجی.

## 13. تصمیم‌های معماری که از این dump به‌تنهایی نتیجه نمی‌شوند

این فایل به‌تنهایی مجوز نمی‌دهد که:
- پروتکل XML را کامل و قطعی اعلام کنیم؛
- تمام متدهای نام‌برده را در dispatcher فعال کنیم؛
- پاسخ موفق ساختگی برای متد ناشناخته بسازیم؛
- Word COM را یک‌به‌یک به UNO ترجمه کنیم؛
- ImageGear، TIFF، SANE یا CUPS را معادل کامل اجزای Windows فرض کنیم؛
- ادعا کنیم Almas end-to-end کار می‌کند.

## 14. ارتباط با مستندات موجود

این سند مکمل تحلیل‌های زیر است و جایگزین آن‌ها نیست:

- `WORD-DOCUMENT-PROTOCOL-ANALYSIS.md` — envelope و گردش‌کار Word
- `WORD-LIFECYCLE-STATIC-TRACE.md` و `OFFICE-COM-ANALYSIS.md` — چرخه عمر Office
- `HTTP-LOCAL-API-ANALYSIS.md` — سرویس HTTP محلی
- `IMAGE-TOOLS-DFM.md`, `SIMPLE-IMAGE-EDITOR-DFM.md`, `SCAN-PREVIEW-DFM.md` — فرم‌های تصویر و اسکن
- `Imaging-Dependency-Map.md`, `IMAGE-CALL-GRAPH.md`, `GEAR-API-CALLS.md` — وابستگی‌ها و مسیرهای تصویر
- `SCANNER-INTERFACE-ANALYSIS.md` — قرارداد اسکنر
- `PROJECT-STATUS.md` و `LINUX-NATIVE-IMPLEMENTATION-PLAN.md` — وضعیت و برنامه پیاده‌سازی

**معیار پذیرش نهایی تغییر نکرده است:** ارتباط واقعی Almas با bridge بومی Linux، بازشدن Writer، انجام عملیات سند، بازگشت پاسخ/فایل به Almas و تأیید ذخیره‌شدن نتیجه. اجرای نسخه Windows زیر Wine معیار پذیرش محصول نیست.
