# راهنمای اجرای سرویس EMWAT در Ubuntu

> **وضعیت سند:** این راهنمای کوتاه‌تر قدیمی است. مرجع عملیاتی اصلی و به‌روز، [راهنمای سرویس systemd و نشست دسکتاپ](EMWAT-SYSTEMD-SERVICE-OPERATIONS.md) است؛ به‌ویژه برای نصب آفلاین، autostart، توقف امن هنگام بازبودن Writer و عیب‌یابی نشست گرافیکی. این فایل فقط برای حفظ مسیر و فرمان‌های عمومی قدیمی نگه داشته شده است.

این راهنما فقط عملیات عمومی سرویس محلی EMWAT را توضیح می‌دهد. هیچ آدرس وب‌سایت یا دامنهٔ سامانهٔ متصل‌شونده در این سند ثبت نمی‌شود.

## معماری سرویس

پل EMWAT به‌صورت یک **systemd user service** اجرا می‌شود؛ بنابراین فرمان‌های آن با `systemctl --user` هستند و معمولاً نباید برای مدیریت روزمرهٔ آن از `sudo systemctl` استفاده کرد.

نام واحد سرویس:

```text
emwat-linux-bridge.service
```

سرویس HTTP محلی به‌طور پیش‌فرض روی loopback و پورت `1984` گوش می‌دهد. این listener برای دسترسی محلی است و نباید بدون طراحی و بازبینی امنیتی روی رابط شبکهٔ عمومی منتشر شود.

## نصب و فعال‌سازی خودکار

پس از نصب بستهٔ EMWAT، سرویس را برای شروع خودکار در نشست کاربر فعال و همان لحظه اجرا کنید:

```bash
systemctl --user enable --now emwat-linux-bridge.service
```

اگر بسته نصب شده ولی واحد systemd هنوز در دسترس نیست، ابتدا وجود فایل واحد را بررسی کنید:

```bash
systemctl --user cat emwat-linux-bridge.service
```

اگر فایل واحد تازه نصب یا تغییر کرده است، systemd را بازخوانی و سرویس را فعال کنید:

```bash
systemctl --user daemon-reload
systemctl --user enable --now emwat-linux-bridge.service
```

## فرمان‌های روزمره

| عملیات | فرمان |
|---|---|
| وضعیت کامل | `systemctl --user status emwat-linux-bridge.service --no-pager --full` |
| فقط وضعیت فعال/غیرفعال | `systemctl --user is-active emwat-linux-bridge.service` |
| بررسی فعال‌سازی هنگام ورود | `systemctl --user is-enabled emwat-linux-bridge.service` |
| راه‌اندازی مجدد | `systemctl --user restart emwat-linux-bridge.service` |
| توقف موقت | `systemctl --user stop emwat-linux-bridge.service` |
| شروع مجدد پس از توقف | `systemctl --user start emwat-linux-bridge.service` |
| غیرفعال‌کردن شروع خودکار | `systemctl --user disable emwat-linux-bridge.service` |

برای مشاهدهٔ فرمان اجرایی و PID ثبت‌شده توسط systemd:

```bash
systemctl --user show emwat-linux-bridge.service -p MainPID -p ExecStart
```

## بررسی سلامت سرویس

ابتدا وضعیت واحد و سپس listener محلی را بررسی کنید:

```bash
systemctl --user is-active emwat-linux-bridge.service
ss -ltnp 'sport = :1984'
```

در نسخه‌ای که مسیرهای سازگاری runtime در آن فعال‌اند، دو بررسی HTTP پایه قابل استفاده‌اند:

```bash
curl -i --max-time 3 http://127.0.0.1:1984/
curl -i --max-time 3 'http://127.0.0.1:1984/?heartbeat'
```

رفتار مورد انتظار برای probe ریشه، پاسخ HTTP با کد `200` و بدنهٔ خالی است. مسیر heartbeat باید پاسخ HTTP `200` با متن `TickTack` بدهد. این دو probe فقط زنده‌بودن listener را می‌سنجند؛ موفقیت گردش‌کار کامل سند یا اتصال کلاینت را اثبات نمی‌کنند.

## مشاهدهٔ گزارش‌ها

نمایش ۵۰ خط آخر:

```bash
journalctl --user -u emwat-linux-bridge.service -n 50 --no-pager
```

مشاهدهٔ زندهٔ لاگ‌ها هنگام بازتولید مشکل:

```bash
journalctl --user -u emwat-linux-bridge.service -f
```

لاگ‌های چند دقیقهٔ اخیر:

```bash
journalctl --user -u emwat-linux-bridge.service --since "10 minutes ago" --no-pager
```

برای خروج از حالت دنبال‌کردن لاگ‌ها، `Ctrl+C` را بزنید.

## عیب‌یابی اولیه

### سرویس فعال نیست

```bash
systemctl --user status emwat-linux-bridge.service --no-pager --full
journalctl --user -u emwat-linux-bridge.service -n 100 --no-pager
```

اولین خطای واقعی را در لاگ پیدا کنید؛ صرفاً اجرای مجدد سرویس بدون بررسی علت، عیب‌یابی محسوب نمی‌شود.

### سرویس فعال است اما پورت باز نیست

```bash
systemctl --user show emwat-linux-bridge.service -p MainPID -p ExecStart
ss -ltnp 'sport = :1984'
journalctl --user -u emwat-linux-bridge.service -n 80 --no-pager
```

اگر فرایند دیگری پورت `1984` را اشغال کرده باشد، سرویس ممکن است نتواند listener را ایجاد کند. پیش از متوقف‌کردن هر فرایند، مالک آن را شناسایی کنید.

### پاسخ heartbeat دریافت نمی‌شود

```bash
curl -v --max-time 3 'http://127.0.0.1:1984/?heartbeat'
```

هم‌زمان لاگ سرویس را بررسی کنید. خطای اتصال معمولاً به listener یا وضعیت سرویس مربوط است؛ پاسخ HTTP غیرمنتظره می‌تواند به مسیر درخواست یا نسخهٔ نصب‌شده مربوط باشد.

### پس از تغییر فایل واحد

```bash
systemctl --user daemon-reload
systemctl --user restart emwat-linux-bridge.service
systemctl --user status emwat-linux-bridge.service --no-pager --full
```

### خطای مجوز یا محیط اجرا

سرویس user با مجوز همان کاربر اجرا می‌شود. از اجرای دستی ماژول Python با `sudo` خودداری کنید؛ این کار ممکن است فایل‌های پروفایل و داده‌های کاربر را با مالکیت root ایجاد کند. برای تشخیص مسیر و کاربر اجراکننده از `systemctl --user show ... -p ExecStart -p MainPID` و `systemctl --user status` استفاده کنید.

## اطلاعات لازم برای گزارش اشکال

در صورت ادامهٔ مشکل، خروجی این مجموعه را همراه با شرح زمان و عملی که خطا را ایجاد کرده ارسال کنید:

```bash
systemctl --user status emwat-linux-bridge.service --no-pager --full
systemctl --user show emwat-linux-bridge.service -p MainPID -p ExecStart
ss -ltnp 'sport = :1984'
journalctl --user -u emwat-linux-bridge.service -n 100 --no-pager
```

پیش از انتشار عمومی گزارش‌ها، اطلاعات محرمانه، مسیرهای شخصی یا داده‌های سند را بازبینی و در صورت لزوم حذف کنید.

## محدودهٔ این راهنما

این سند اجرای سرویس و probeهای محلی را پوشش می‌دهد. تنظیمات اتصال کلاینت، آدرس‌های مبدأ مجاز، محتوای درخواست‌ها و جزئیات سامانه‌های بیرونی عمداً در این راهنمای عمومی درج نشده‌اند. برای بررسی آن بخش‌ها باید از مستندات داخلیِ کنترل‌شده استفاده شود.
