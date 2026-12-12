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

## وضعیت فعلی

پروژه اکنون یک بسته آفلاین آزمایشی برای Ubuntu 26.04 LTS amd64 دارد. بسته شامل پل Python، سرویس systemd کاربر، وابستگی‌های لازم و binding سازگار UNO است؛ LibreOffice و فونت‌ها داخل بسته قرار نمی‌گیرند. نصب بسته در CI داخل محیط تمیز و بدون شبکه موفق شده و پوشش تست Python، GTK، Debian و LibreOffice UNO نیز روی آخرین سرآیند کد تأیید شده است.

این وضعیت به معنی پذیرش نهایی نیست: اتصال زنده Almas، نگاشت واقعی تمام فیلدهای Word به Writer، درج و حفظ امضای تصویری، رفتار Save/Cancel در قرارداد Almas و آزمون چاپگر/اسکنر فیزیکی همچنان نیازمند پذیرش روی Ubuntu واقعی هستند. فیلدهای مبهم و مقصدهای Writer حدس زده نمی‌شوند.

آخرین وضعیت دقیق، SHA بسته، نتیجه CI و موانع انتشار در [گزارش وضعیت مهندسی](docs/PROJECT-STATUS.md) و [ممیزی بسته آفلاین و تشخیص Almas](docs/OFFLINE-PACKAGE-AND-ALMAS-DIAGNOSTIC-REAUDIT-2026-12-12.md) ثبت شده‌اند. راهنمای نصب بسته در [راهنمای بسته آفلاین Ubuntu 26.04](docs/UBUNTU-26.04-OFFLINE-BUNDLE.md) قرار دارد.

گزارش کامل وضعیت، شواهد، موارد نامشخص و گام‌های بعدی در این فایل نگهداری می‌شود:

- [گزارش وضعیت و نقطه ادامه پروژه](docs/PROJECT-STATUS.md)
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

## نقطه ادامه پروژه

با توجه به کاربرد واقعی که از کاربر تأیید شده، اولویت بعدی دیگر صرفاً توسعه موتور اسکن نیست. ابتدا باید قرارداد ارتباطی bridge مرورگر و سرویس Windows، dispatch متدها و انتقال فایل را از روی BPL و یک سناریوی runtime استخراج کنیم. سپس یک نمونه انتها‌به‌انتها برای نامه متنی با LibreOffice بسازیم. موتور تصویر و اسکن حفظ می‌شود و پس از روشن‌شدن گردش‌کار نامه‌های تصویری تکمیل خواهد شد.

برای ترتیب دقیق کارها و مواردی که هنوز نیازمند آزمایش هستند، [تحلیل گردش‌کار واقعی EMWAT](docs/PRODUCT-WORKFLOW-ANALYSIS.md) و [گزارش وضعیت پروژه](docs/PROJECT-STATUS.md) را ببینید.

## Session continuity

For the current project decisions, implementation boundaries, and next-session checklist, see [docs/SESSION-HANDOFF.md](docs/SESSION-HANDOFF.md).

## وضعیت پیاده‌سازی هسته Linux

در شاخه توسعه فعلی، اجزای زیر پیاده‌سازی شده‌اند:

- **HTTP bridge:** listener محدود به IPv4 loopback، heartbeat و init route، کنترل Origin/Host و framing، سقف درخواست/پاسخ و timeout.
- **Protocol:** parser محافظه‌کارانه XML و dispatcher با allowlist؛ کلاس متد هرگز به‌صورت پویا import نمی‌شود.
- **EditWordDocument:** decode کردن Base64 تأییدشده‌ی `wordConfig` و `wordBody`، اعتبارسنجی حدود اندازه و نگه‌داشتن `signData` به‌صورت opaque text تا زمان اثبات encoding کامل آن.
- **Writer:** اجرای close-driven با LibreOffice UNO، snapshot نهایی DOC و بازگرداندن پاسخ موفق با envelope مشاهده‌شده‌ی `response-word`.
- **Recovery:** snapshot دوره‌ای محلی، catalog و restore صریح؛ retention و AES-256-GCM رمزگذاری‌شده opt-in هستند و کلید رمزگذاری از Secret Service گرفته می‌شود.
- **Scanner:** backend مبتنی بر SANE با اعتبارسنجی گزینه‌ها، ترکیب planar RGB و batch محدود ADF simplex؛ سخت‌افزار واقعی هنوز آزمایش نشده و duplex عمداً فعال نشده است.

تست‌ها شامل Python unit/transport، build و ASan/UBSan برای native core و roundtrip واقعی LibreOffice UNO هستند. آخرین ترکیب کد تأییدشده در 2026-11-18:

- Python bridge: [run 44305529480](https://github.com/meicamghe/EMWAT-Linux/actions/runs/44304965568) — 198 تست، 196 موفق و 2 تست اختیاری UNO skip شدند.
- Native build + ASan/UBSan: [run 44305529408](https://github.com/meicamghe/EMWAT-Linux/actions/runs/44304965055) — هر دو job موفق.
- LibreOffice UNO: [run 44305529564](https://github.com/meicamghe/EMWAT-Linux/actions/runs/44304965075) — runtime و roundtrip واقعی Writer موفق.


### آخرین تأییدهای اجرایی — 2026-11-23

- Python bridge در head `4c43ae3c836f845751b4e9d8c462758ab6a1a2c1`: [workflow 45195106455](https://github.com/meicamghe/EMWAT-Linux/actions/runs/45195106455)، 292 تست اجرا شد؛ 289 موفق و 3 مورد اختیاری skip.
- GTK 4 در همان head: [workflow 45195106572](https://github.com/meicamghe/EMWAT-Linux/actions/runs/45195106572)، هر 7 تست runtime موفق؛ تست رقابت Start/Shutdown نیز موفق شد. نصب/اعتبارسنجی/حذف لانچر per-user با مسیر دارای فاصله نیز موفق بود.
- Native در همان head: [workflow 45195106435](https://github.com/meicamghe/EMWAT-Linux/actions/runs/45195106435)، build/CTest برابر 4/4، ASan/UBSan برابر 4/4، staged install و چرخه نصب/ارتقای بسته توسعه Debian موفق.
- LibreOffice UNO: [workflow 45194019476](https://github.com/meicamghe/EMWAT-Linux/actions/runs/45194019476)، 25 تست موفق روی والد کد معادل؛ تغییرات بعدی فقط GTK و مستندات بوده‌اند و کد UNO تغییر نکرده است.
- این نتایج پذیرش end-to-end الماس گام یا آمادگی انتشار را ثابت نمی‌کنند؛ موانع انتشار در [ماتریس پذیرش](docs/RELEASE-ACCEPTANCE-MATRIX.md) آمده‌اند.

### مواردی که هنوز تکمیل نشده‌اند

- اجرای end-to-end از صفحه واقعی الماس گام و بررسی دقیق Origin، پیام‌ها و پاسخ‌ها.
- mapping معنایی همه فیلدهای Word به Writer و آزمون با fixture بی‌خطر و واقعی.
- encoding و association کامل `signData`، تصویر/امضا و فیلدهای سفارشی.
- قرارداد wire response برای Cancel و Discard؛ این سیاست هنوز تزریق‌شدنی است و حدس زده نشده.
- تکمیل GUI یکپارچه برای تنظیمات، مدیریت اسکن و پیکربندی/مدیریت سرویس؛ پوسته GTK4 و Recovery picker اولیه موجودند.
- بسته‌بندی کامل برنامه (Python bridge + UNO + GTK + سرویس و سیاست ارتقا/مهاجرت)؛ entrypoint و اسکریپت نصب/حذف لانچر per-user موجودند.
- آزمون سخت‌افزار اسکنر، ADF/duplex و سازگاری Windows `.easz`.

**وضعیت انتشار:** تغییرات روی PR شماره ۲ در حالت Draft نگه داشته شده‌اند و هنوز به main ادغام نشده‌اند. این مخزن یک هسته‌ی در حال توسعه است، نه محصول آماده‌ی نصب و استفاده‌ی روزمره.


## آخرین پذیرش دستی Writer — 2026-11-23

رفتار قابل مشاهده‌ی LibreOffice Writer برای سه حالت Save، Don't Save و
Cancel-سپس-بستن دوباره، روی Ubuntu آزمایش شده و موفق بوده است. نسخه برگشتی
از آخرین وضعیت ذخیره‌شده‌ی تأییدشده ساخته می‌شود؛ snapshot بازیابی دوره‌ای
جایگزین پاسخ نهایی نیست. جزئیات و شواهد markerها در
[گزارش تست تعاملی Writer](docs/WRITER-CLOSE-ACCEPTANCE-TEST.md) آمده است.

این نتیجه فقط رفتار محلی Writer/UNO را می‌پوشاند. اتصال زنده به صفحه الماس گام،
قرارداد دقیق پاسخ‌های Windows برای Cancel/Discard، mapping کامل فیلدهای Word،
رابط کامل دسکتاپ و بسته نصب نهایی هنوز تکمیل نشده‌اند. پروژه هنوز آماده انتشار
یا استفاده عملیاتی نیست.

## Latest component verification — 2026-11-29

- Python bridge run [#1657](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46257554716) passed **346 tests, 3 skipped**.
- GTK desktop smoke run [#722](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46257554732) passed.
- Debian application package lifecycle run [#489](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46257554785) passed build, install, upgrade and removal.
- Native image core run [#908](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46257554819) passed build/CTest, ASan/UBSan and Debian package lifecycle.
- Ubuntu 26.04 amd64 offline installer run [#9](https://github.com/meicamghe/EMWAT-Linux/actions/runs/46257554827) passed the clean-container installation with networking disabled, doctor/entry-point checks, and artifact upload. Artifact: `emwat-linux-offline-ubuntu-26.04-amd64` (about 218 MB).

The seven parallel reverse-engineering follow-up jobs are not all complete yet: native regression passed in both workflows and ImageEn acquisition passed; image UI/VMT, Word print COM, scanner result ownership and Word printer-thread analysis were still running at the latest poll. Do not report those lanes as fully closed until their runs and artifacts are reviewed.

These are component and packaging CI results, not release acceptance. Live Almas browser integration and Almas persistence, complete WordConfig/signature/image mapping, Windows .easz interoperability, physical scanner/printer acceptance, and TIFF byte parity remain open. PR #6 is Draft/open/unmerged (base: `feature/recovery-retention-policy`); do not merge without explicit instruction.
