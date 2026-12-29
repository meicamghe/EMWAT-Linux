# EMWAT Linux — current project status (2026-12-28)

**Current authority:** [docs/CURRENT-STATUS-2026-12-28.md](docs/CURRENT-STATUS-2026-12-28.md). The remainder of this file contains the 2026-12-15 consolidated audit and later historical addenda; those snapshots are preserved for evidence but are not the live status source.

**Current decision:** engineering candidate only; not production-approved. No final Linux package or release is authorized. Native Linux remains the product; Wine is not a runtime dependency.

---

# EMWAT-Linux

بازسازی بومی EMWAT برای Linux با هدف حفظ گردش‌کار واقعی الماس گام از طریق LibreOffice Writer. هدف محصول فقط Linux است؛ Windows صرفاً مرجع تحلیل و سازگاری است.

> نسخه نهایی قرار نیست با Wine اجرا شود. فایل‌های Windows فقط مرجع تحلیل و سازگاری هستند.

## تصمیم‌های قطعی محصول و معماری

- فقط Linux؛ توسعه نسخه یا نصب‌کننده Windows در دامنه پروژه نیست.
- رابط کنترلی سبک: GTK 4 با Python/PyGObject؛ بدون Qt/PySide و بدون هزینه مجوز.
- ویرایش سند: LibreOffice Writer از طریق UNO؛ GTK ویرایشگر سند نیست.
- نقش EMWAT: پل محلی بین سامانه مکاتبات الماس و Writer؛ دریافت سند، اجرای گردش‌کار ویرایش و بازگرداندن نتیجه به الماس.
- هسته پروتکل، هماهنگ‌کننده سند، UNO، Recovery و Scanner مستقل از GTK باقی می‌مانند؛ GUI فقط لایه نمایش است.

مرجع قطعی و جزئیات تصمیم‌ها: [تصمیم‌های محصول Linux و معماری](docs/LINUX-PRODUCT-DECISIONS.md).

## کاربرد واقعی و هدف پروژه

EMWAT واسط محلی بین اتوماسیون تحت وب الماس گام و برنامه‌های دسکتاپ کاربر است. گردش‌کار اصلی شناخته‌شده، دریافت اطلاعات و قالب نامه از الماس گام، بازکردن Word برای تکمیل/ویرایش نامه و بازگرداندن فایل پس از پایان کار به همان سامانه است. بعضی نامه‌ها نیز کاملاً تصویری‌اند؛ بنابراین قابلیت‌های اسکن و پردازش تصویر در دامنه پروژه باقی می‌مانند.

جزئیات تأییدشده، شواهد فنی، موارد نامشخص و نقشه راه بازتنظیم‌شده در [تحلیل گردش‌کار واقعی EMWAT](docs/PRODUCT-WORKFLOW-ANALYSIS.md) ثبت شده‌اند.

### معماری پردازش تصویر و امضا — دو مسیر مستقل

در نقشه معماری عمومی، «تصویر» نباید یک زیرسامانه واحد و یکپارچه فرض شود. شواهد مهندسی معکوس فعلی دو مسیر مجزا را نشان می‌دهد:

1. **تصویر امضا و متن امضا (signData / ProcessWords):** داده امضا از تنظیمات XML و مسیر GetCaptionItemFont دریافت و در فایل موقت درخواست‌محور مرحله‌بندی می‌شود؛ مسیر بومی مرجع سپس از رندر متنی روی bitmap/canvas و خروجی JPEG استفاده می‌کند. در نسخه Linux، مرحله‌بندی payload به‌تنهایی به معنی نمایش موفق تصویر در Writer نیست؛ اتصال قطعی هر segment به Range/InlineShape و anchor متناظر هنوز مرز باز اعتبارسنجی است.
2. **تصاویر ضمیمه/بدنه نامه (letterImages):** مسیر مستقل CreateImageFile → PrintWordDoc در EmwatDocPrintHandlerUnit مجموعه تصاویر نامه را پردازش می‌کند. این مسیر نباید با rasterizer مربوط به signData ادغام یا جایگزین شود؛ نوع دقیق بعضی ورودی‌ها و معنای کامل مسیر/متدهای داخلی هنوز در حال بررسی است.

هر دو مسیر در نهایت باید با چرخه عمر همان نامه و فضای موقت اختصاصی آن محدود بمانند؛ داده یا فایل موقت یک نامه نباید به نامه دیگر نشت کند. تا وقتی crosswalk هم‌سندِ XML، payload، Word Range/InlineShape و گرافیک Writer اثبات نشده، تغییر گرافیک Writer و انتساب هویت امضاکننده باید fail-closed باقی بماند.

- [قرارداد rasterizer و تفکیک signData از letterImages](docs/WORD-SIGNTEXT-RASTERIZER-AND-DIRECTION-CONTRACT-2026-12-29.md)
- [ردیابی تکمیلی مسیر تصویر امضا و مرز درج Word](docs/WORD-NATIVE-SIGNATURE-IMAGE-TRACE-ADDENDUM-2026-12-26.md)
- [اختلاف getter/setter ویژگی XML به نام FieldId](docs/WORD-XML-FIELDID-GETTER-SETTER-MISMATCH-2026-12-26.md)

نقشه GitDiagram یک نمای تولیدشده از شاخه پیش‌فرض مخزن است، نه مرجع قراردادهای runtime یا وضعیت شاخه‌های توسعه؛ پس از ادغام تغییرات مستندشده در شاخه پیش‌فرض و بازتولید نقشه، این جزئیات باید در آن بازتاب پیدا کنند.

## وضعیت فعلی — 2026-12-15

مخزن دارای پیاده‌سازی بومی bridge، سرویس per-user، اتصال LibreOffice Writer از طریق UNO، Recovery، پنجره مدیریت GTK 4 و بسته آزمایشی آفلاین Ubuntu 26.04 است. این وضعیت یک **نامزد مهندسی** است، نه نسخه انتشار.

### شواهد کاربر روی سیستم هدف
- پنجره مدیریت باز شده و کاربر نمایش آن را تأیید کرده است.
- یک گردش‌کار واقعی بازکردن نامه، ذخیره و بستن LibreOffice موفق گزارش شده است؛ تکرار جلسات و بازگشت/ذخیره نهایی در Almas هنوز کامل تأیید نشده است.
- سرویس در یک نشست پس از راه‌اندازی سیستم `enabled` و `active` بوده و `/healthz` و heartbeat پاسخ موفق داده‌اند.
- با این حال، اولین درخواست Almas پس از بوت در یک رخداد Writer را باز نکرد و Restart دستی سرویس مشکل را برطرف کرد. علت ریشه‌ای هنوز اثبات نشده است.

### موانع اصلی باز
- استفاده امن از پروفایل اصلی LibreOffice و ماندگاری تنظیمات رابط کاربری (Issue #23).
- آمادگی واقعی Almas → Writer پس از بوت، بدون Restart دستی (Issue #24).
- تکمیل مسیر واقعی تصاویر امضا و جداسازی داده دو نامه مستقل (Issue #31).
- خروج سرویس در صورت خرابی thread داخلی Bridge و هماهنگی توقف با سند باز (Issues #33 و #35).
- جلوگیری از مسدودشدن پنجره مدیریت هنگام بررسی وضعیت سرویس و پاک‌سازی کامل پردازش‌های متعلق به هر نامه (Issues #39 و #41).
- حفظ رفتار نامه‌های فقط‌خواندنی/محافظت‌شده و تفکیک آن از نامه‌های ساخته‌شده توسط کاربر (Issue #37).

### وضعیت CI و انتشار
- PRهای #26، #27، #29 و #32 روی commitهای مشخص، تست‌های CI اصلی و بسته آفلاین را با موفقیت گذرانده‌اند.
- PRهای #34 و #36 نیز هر سه workflow اصلی خود را با موفقیت گذرانده‌اند؛ تست واقعی Ubuntu هنوز لازم است.
- PR #40 روی head فعلی چهار workflow اصلی و تست GTK را گذرانده (۴۴۱ تست Python، ۵ مورد skip)؛ یک مسیر تحلیل عمیق هنوز در حال اجراست.
- PR #42 چهار workflow اصلی، UNO، بسته Debian و بسته آفلاین را گذرانده (۴۴۳ تست Python، ۵ مورد skip)؛ چهار مسیر تحلیل عمیق هنوز در حال اجرا هستند.
- تست‌های CI/UNO و بسته نصب در container جایگزین تست واقعی Almas، بوت دسکتاپ، سند محافظت‌شده یا دستگاه فیزیکی نیستند.
- شاخه `main` هنوز تغییرات توسعه را دریافت نکرده است. شاخه یکپارچه‌سازی `integration/reconcile-main-20261215` از head فعلی `main` ساخته شده و به‌صورت Draft در [PR #47](https://github.com/meicamghe/EMWAT-Linux/pull/47) در حال اعتبارسنجی است. تا پایان CI و پذیرش واقعی Ubuntu، هیچ ادغامی در `main` انجام نشده است. (Issue #43)
- وضعیت عمومی مخزن، مجوز انتشار و منشأ فایل‌های تحلیل اختصاصی باید بررسی شود ([Issue #44](https://github.com/meicamghe/EMWAT-Linux/issues/44)).
- هیچ نسخه‌ای برای انتشار نهایی تأیید نشده است. شرط تحویل کاربر ــ رفع و تأیید واقعی حداقل نیمی از ایرادهای فهرست‌شده ــ همچنان برقرار است.

گزارش کامل وضعیت، شواهد، موارد نامشخص و گام‌های بعدی در این فایل نگهداری می‌شود:

- [گزارش وضعیت و نقطه ادامه پروژه](docs/PROJECT-STATUS.md)
- [گزارش نصب و تشخیص Ubuntu 26.04 در ماشین هدف — 2026-12-16](docs/UBUNTU-26.04-TARGET-INSTALL-REPORT-2026-12-16.md)
- [شواهد عمومی رسمی سازنده و لینک دموی الماس‌گام — 2026-12-16](docs/VENDOR-PUBLIC-EVIDENCE-AND-ALMAS-DEMO-2026-12-16.md)
- [ماتریس پذیرش و موانع انتشار](docs/RELEASE-ACCEPTANCE-MATRIX.md)
- [راهنمای اصلی عملیات سرویس و نشست دسکتاپ](docs/EMWAT-SYSTEMD-SERVICE-OPERATIONS.md)
- [فهرست رشته‌ها و متدهای EmwatMethods.bpl](docs/EMWATMETHODS-STRING-INVENTORY-2026-11-29.md)
- [رفع شکست CI نصب‌کننده آفلاین Ubuntu 26.04](docs/OFFLINE-INSTALLER-CI-FIX-2026-11-29.md)
- [نقشه جامع پوشش مهندسی معکوس و اولویت‌بندی کارها](docs/REVERSE-ENGINEERING-MASTER-PLAN.md)
- [تحلیل IPC و چرخه عمر Agent و Service](docs/AGENT-SERVICE-IPC-ANALYSIS.md)
- [تحلیل آرشیو SevenZip و AutoSave](docs/SEVENZIP-ARCHIVE-ANALYSIS.md)
- [تحلیل گیرندگان و رونوشت در Word](docs/WORD-RECIPIENT-CC-ANALYSIS.md)
- [ماتریس پذیرش و موانع انتشار](docs/RELEASE-ACCEPTANCE-MATRIX.md)
- [قرارداد چرخه ارتباطی Almas و Writer و مرزهای Save/Close/Cancel](docs/ALMAS-WRITER-LIFECYCLE-CONTRACT.md)
- [شواهد و مرز سازگاری آرشیو Windows .easz](docs/EASZ-ARCHIVE-FORMAT.md)
- [قرارداد Recovery و رمزنگاری اختیاری AES-GCM](docs/RECOVERY-RETENTION.md)
- [قرارداد کاتالوگ و بازیابی Recovery](docs/RECOVERY-CATALOG.md)
- [طراحی UX انتخاب و بازیابی نسخه‌ها](docs/RECOVERY-PICKER-UX.md)
- [نقشه پیاده‌سازی بومی لینوکس و مسیرهای موازی](docs/LINUX-NATIVE-IMPLEMENTATION-PLAN.md)
- [راهنمای نصب Ubuntu و مرزهای پذیرش یکپارچه‌سازی](docs/UBUNTU-INSTALLATION-AND-INTEGRATION.md)
- [گزارش‌گیری خودکار و محلی Word/Writer](docs/LOCAL-DIAGNOSTICS.md)
- [آماده‌سازی سرویس پس از ورود به نشست دسکتاپ](docs/DESKTOP-SESSION-STARTUP-READINESS-2026-12-13.md)
- [اتصال پنجره GTK به مدیریت سرویس systemd](docs/GTK-MANAGEMENT-WINDOW-AND-SYSTEMD-CONTROL-2026-12-13.md)
- [ثبت فوری نسخه پایه و ذخیره پس از Save در Recovery](docs/RECOVERY-IMMEDIATE-BASELINE-AND-SAVE-CAPTURE-2026-12-13.md)
- [ثبت محلی اختیاری WordConfig، WordBody و تصاویر امضا](docs/OPT-IN-LOCAL-WORD-PAYLOAD-CAPTURE-2026-12-13.md)
- [آماده‌سازی systemd کاربر در نصب](docs/INSTALLER-USER-MANAGER-READINESS-2026-12-13.md)
- [نگاشت Field.Result.Text و تشخیص چیدمان گیرنده](docs/WORDCONFIG-RESULT-TEXT-UPDATE-2026-12-13.md)
- [نصب و حذف per-user لانچر دسکتاپ](packaging/README.md)
- [اعتبارسنجی runtime نسخه Windows با Winux/Wine](docs/WINUX-RUNTIME-VALIDATION.md)
- [تحلیل گردش‌کار واقعی EMWAT در الماس گام](docs/PRODUCT-WORKFLOW-ANALYSIS.md)
- [تحلیل connector و ساختار XML گردش‌کار Word](docs/WORD-DOCUMENT-PROTOCOL-ANALYSIS.md)
- [تحلیل ایستای چرخه Word و اختلاف VMT/TD32](docs/WORD-LIFECYCLE-STATIC-TRACE.md)
- [تحلیل سرویس HTTP محلی و bridge](docs/HTTP-LOCAL-API-ANALYSIS.md)
- [تحلیل Import Table و وابستگی‌های Windows](docs/IMPORT-TABLE-ANALYSIS.md)
- [تحلیل Office Automation و COM](docs/OFFICE-COM-ANALYSIS.md)
- [تحلیل COM و PE Resourceهای استخراج‌شده](docs/RESOURCE-ANALYSIS.md)
- [تحلیل ساختار فرم تنظیمات چاپ Word](docs/WORD-PRINT-OPTION-DFM.md)
- [مهندسی معکوس GAM Virtual Printer و تنظیمات چاپگر مجازی](docs/GAM-VIRTUAL-PRINTER-REVERSE-ENGINEERING.md)
- [طرح سازگاری چاپگر Linux و قرارداد CUPS/IPP](docs/PRINTER-COMPATIBILITY-PLAN.md)
- [تحلیل فرم پیش‌نمایش اسکن و ابزارهای تصویر](docs/SCAN-PREVIEW-DFM.md)
- [تحلیل فرم اصلی مدیریت و ویرایش تصاویر](docs/IMAGE-TOOLS-DFM.md)
- [تحلیل ویرایشگر ساده تصویر و مقایسه سه فرم](docs/SIMPLE-IMAGE-EDITOR-DFM.md)
- [نقشه وابستگی‌های ImageGear و ImageEn](docs/Imaging-Dependency-Map.md)
- [گراف فراخوانی‌های تصویر و اسکن](docs/IMAGE-CALL-GRAPH.md)
- [تحلیل دقیق APIهای ImageGear](docs/GEAR-API-CALLS.md)
- [مهندسی معکوس افزونه ImageGear GIF/LZW](docs/IMAGEGEAR-LZW-GIF-REVERSE-ENGINEERING.md)
- [تحلیل قرارداد انتخاب اسکنر و رابط‌های callback](docs/SCANNER-INTERFACE-ANALYSIS.md)
- ابزار [استخراج GUID/ProgID و Resourceها](tools/EMWAT-COM-Resource-Analyzer.py)

## گزارش‌ها و فایل‌های مرجع موجود

- `EMWAT_Extracted.zip` — آرشیو فایل‌های استخراج‌شده برای تحلیل
- `EmwatService.exe-strings.txt`
- `EmwatAgent.exe-strings.txt`
- `EmwatMethods.bpl1-strings.txt`
- `EMWAT-Analysis-Results.txt` — خروجی فیلترشده و تجمیع‌شده
- `EMWAT-Import-Report.txt` — خروجی Import Table سه فایل اصلی

گزارش‌های رشته‌ای فقط سرنخ هستند؛ وجود نام یک کلاس یا کتابخانه به‌تنهایی فعال‌بودن یک قابلیت را ثابت نمی‌کند.

## اصول توسعه

1. هدف، نسخه مستقل و بومی Linux است؛ Wine بخشی از راهکار نهایی نیست.
2. پیش از پیاده‌سازی، API، دیتابیس، فایل‌ها، فرمول‌ها و گردش‌کارهای نسخه اصلی مستند شوند.
3. Python زبان اصلی پل و برنامه است؛ رابط گرافیکی سبک با GTK 4 و PyGObject ساخته می‌شود.
4. LibreOffice Writer از طریق UNO موتور ویرایش سند در Linux است؛ سازگاری باید با تست واقعی تأیید شود.
5. رابط GTK فقط کنترل/تنظیمات/Recovery/وضعیت را ارائه می‌کند و نباید منطق پروتکل یا سند را در خود جای دهد.
6. هیچ موتور دیتابیسی تا زمان شناسایی شواهد واقعی به‌عنوان انتخاب نهایی تثبیت نشود.
7. فایل‌های اجرایی، داده‌های مشتریان، کلیدها و اطلاعات محرمانه نباید در مخزن عمومی قرار بگیرند. گزارش‌های خام نیز پیش از commit باید از نظر اطلاعات حساس بازبینی شوند.

## نقطه ادامه پروژه — وضعیت 2026-12-12

اولویت فعلی، پذیرش بسته آفلاین روی Ubuntu 26.04 واقعی و بستن موانع یکپارچه‌سازی است؛ نه بازگشت به مرحله تحلیل اولیه bridge. بسته آفلاین آزمایشی ساخته شده و نصب آن در CI بدون شبکه تأیید شده است. جزئیات نسخه و checksum در [راهنمای بسته آفلاین](docs/UBUNTU-26.04-OFFLINE-BUNDLE.md) آمده است.

گام‌های باز:
- نصب بسته روی دسکتاپ Ubuntu 26.04 و تأیید تطابق نسخه LibreOffice Writer با UNO binding بسته.
- اجرای همان قالب مشکل‌دار در Almas و دریافت JSON تشخیصی تازه.
- اثبات نگاشت یکتای فیلدهای تاریخ/شماره و جدا نگه‌داشتن `letterId` از `LetterRegistrationNo`.
- تکمیل نگاشت مقصد تصویر امضا و `letterImages`/`signData` با fixture معتبر و آزمون save/reopen.
- پذیرش زنده مسیر Almas → bridge → Writer → پاسخ برگشتی Almas و آزمون چاپگر/اسکنر فیزیکی.
- بازبینی زنجیره PRهای stacked پیش از هر ادغام.

برای وضعیت دقیق CI، شواهد و موانع انتشار به [گزارش وضعیت پروژه](docs/PROJECT-STATUS.md)، [ماتریس پذیرش انتشار](docs/RELEASE-ACCEPTANCE-MATRIX.md) و [گزارش ممیزی بسته و تشخیص Almas](docs/OFFLINE-PACKAGE-AND-ALMAS-DIAGNOSTIC-REAUDIT-2026-12-12.md) مراجعه کنید.

## وضعیت پیاده‌سازی هسته Linux

- **HTTP bridge و امنیت:** سرویس per-user با systemd و listener محدود به loopback؛ کنترل Origin/Host و guard مبدأ والد حفظ شده است.
- **نصب آفلاین:** بسته Ubuntu 26.04 amd64 با dependency closure، سه گزینه ABI برای `python3-uno`، بدون باندل LibreOffice و با پشتیبانی از فونت‌های اختیاری کاربر.
- **Writer:** بازکردن سند، recovery و save/export در UNO؛ به‌روزرسانی exact custom-propertyها و primitive مستقل `XTextRange` موجود است. primitive محدوده‌ای هنوز به mapping قطعی WordConfig-to-Writer در مسیر درخواست تولیدی متصل نشده است.
- **تصاویر و امضا:** inventory و diagnostics متادیتا موجود است؛ درج فقط با مقصد صریح انجام می‌شود و نگاشت واقعی فیلد امضا به frame/anchor هنوز نیازمند fixture است.
- **Scanner/Printer:** زیرساخت CUPS/SANE و مسیر پایه اسکن وجود دارد؛ پذیرش دستگاه فیزیکی، duplex ADF و parity با GAM هنوز تأیید نشده است.
- **تأیید خودکار:** پنج workflow اصلی روی آخرین code/test head موفق شده‌اند؛ این نتیجه جایگزین پذیرش زنده Almas نیست.

## پذیرش دستی Writer (گزارش تاریخی — 2026-11-23)

رفتار قابل مشاهده‌ی LibreOffice Writer برای سه حالت Save، Don't Save و
Cancel-سپس-بستن دوباره، روی Ubuntu آزمایش شده و موفق بوده است. نسخه برگشتی
از آخرین وضعیت ذخیره‌شده‌ی تأییدشده ساخته می‌شود؛ snapshot بازیابی دوره‌ای
جایگزین پاسخ نهایی نیست. جزئیات و شواهد markerها در
[گزارش تست تعاملی Writer](docs/WRITER-CLOSE-ACCEPTANCE-TEST.md) آمده است.

این نتیجه فقط رفتار محلی Writer/UNO را می‌پوشاند. اتصال زنده به صفحه الماس گام،
قرارداد دقیق پاسخ‌های Windows برای Cancel/Discard، mapping کامل فیلدهای Word،
رابط کامل دسکتاپ و بسته نصب نهایی هنوز تکمیل نشده‌اند. پروژه هنوز آماده انتشار
یا استفاده عملیاتی نیست.

## Historical component verification — 2026-11-29

- Python bridge run [#1657](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46257554716) passed **346 tests, 3 skipped**.
- GTK desktop smoke run [#722](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46257554732) passed.
- Debian application package lifecycle run [#489](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46257554785) passed build, install, upgrade and removal.
- Native image core run [#908](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46257554819) passed build/CTest, ASan/UBSan and Debian package lifecycle.
- Ubuntu 26.04 amd64 offline installer run [#9](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46257554827) passed the clean-container installation with networking disabled, doctor/entry-point checks, and artifact upload. Artifact: `emwat-linux-offline-ubuntu-26.04-amd64` (about 218 MB).

The seven parallel reverse-engineering follow-up jobs are not all complete yet: native regression passed in both workflows and ImageEn acquisition passed; image UI/VMT, Word print COM, scanner result ownership and Word printer-thread analysis were still running at the latest poll. Do not report those lanes as fully closed until their runs and artifacts are reviewed.

These are component and packaging CI results, not release acceptance. Live Almas browser integration and Almas persistence, complete WordConfig/signature/image mapping, Windows .easz interoperability, physical scanner/printer acceptance, and TIFF byte parity remain open. PR #6 is Draft/open/unmerged (base: `feature/recovery-retention-policy`); do not merge without explicit instruction.
