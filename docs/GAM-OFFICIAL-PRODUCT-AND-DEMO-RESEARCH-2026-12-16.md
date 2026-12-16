# GAM Official Product and Demo Research — 2026-12-16

## Scope and evidence standard

This note records publicly accessible material published on the official Gamelectronics website and its official online-learning subdomain. It is product-level evidence, not proof of the configuration, version, enabled modules, or permissions of any individual customer deployment.

No customer-system URL, account, cookie, letter, or tenant-specific configuration is included. The demo request form was inspected but **not submitted**; no personal or organizational information was sent.

## Executive findings

1. Gamelectronics publishes a formal **Request Product Demo** page. It says that, after a request, staff will send the requested product demo or contact the requester. The page does not expose a public direct installer/download for the Almas Gam demo.
2. An official online-learning course is publicly readable at the time of inspection: **“دموي سامانه آموزش مجازي”**. Its section is titled **“نمونه يك بخش جهت دمو: ورود به كارتابل اصلی و مشاهده نامه”** and contains a letter-opening lesson plus linked topics covering letter details, content, references, history, actions/replies, signatures, and attachments.
3. The 12:16-minute lesson links to a Main.html file that embeds a Main.swf Flash object. The HTML source explicitly requests Shockwave Flash. This is historical training media, not a modern native browser application; current execution was not verified. A separate 6.swf resource is also listed as “بازنمودن نامه”.
4. The publicly accessible course is useful as a **workflow/acceptance checklist**, but it is not evidence that an anonymous visitor can sign into a live Almas production/demo tenant or perform real transactions. Some linked lesson pages are readable without login; the actual Flash-based lesson/application interaction was not validated.

## Official demo request

- Request page: https://www.gamelectronics.com/fa/demo
- Product page: https://www.gamelectronics.com/fa/product/اتوماسیون-اداری/سیستم-اتوماسیون-اداری-الماس-گام/
- The request form offers product choices including:
  - اتوماسیون اداری الماس
  - سیستم مدیریت مکاتبات
  - سیستم مدیریت آرشیو و اسناد الکترونیکی
  - سیستم مدیریت گردش کار
  - خدمات اسکن اسناد
  - خدمات اوراکل و لینوکس
  - and other Gamelectronics products/services.
- The form requests contact/business information (name, role, organization, phone/mobile, email, address and request description) and a CAPTCHA.
- The page states that staff will send a demo or contact the requester.
- **No request was submitted.** No direct demo package URL was found on the official request page.

## Official product description: Almas Gam

The official Almas Gam product page describes two editions:
- LAN edition for smaller organizations.
- Web edition for larger and geographically distributed organizations.

The same page lists these capabilities for the correspondence/office-automation system:

- Electronic inbox/work cabinet for employees and managers.
- Work calendar and task follow-up.
- Search for correspondence history.
- Reports for operational and management analysis.
- Digital approval/signing using users' private keys and security controls.
- Direct email send/receive from the system.
- Fax-server integration.
- Access control for classified documents.
- Deputies/substitutes for organizational positions with different access levels.
- Automatic document routing/workflow.
- Multiple secretariats with independent operations.
- Direct use of Microsoft Word editing capabilities from inside the system.
- File/message exchange.
- ECE-based correspondence exchange with other office-automation systems.
- Electronic announcement board.

The page separately describes:
- Electronic document/archive management, including scanned electronic copies, metadata/forms, attachments, search, event history, recycle-bin handling and document-loan tracking.
- Workflow management based on the WFMC standard, with routing of documents, information and instructions between organizational units, process tracking, and parallel execution.

These are statements from the vendor's public product description. They do not prove that every module is licensed or enabled in every customer installation.

## Public online-learning material

- Course: https://onlinelearning.gamelectronics.com/course/view.php?id=11
- Course title: “دموي سامانه آموزش مجازي”
- Demonstration section: “نمونه يك بخش جهت دمو: ورود به كارتابل اصلی و مشاهده نامه”
- Letter-opening lesson (12:16): https://onlinelearning.gamelectronics.com/mod/resource/view.php?id=1188&forceview=1
- Lesson launcher: https://onlinelearning.gamelectronics.com/pluginfile.php/1874/mod_resource/content/12/Session%207/Main.html
- Separate “بازنمودن نامه” SWF resource: https://onlinelearning.gamelectronics.com/mod/resource/view.php?id=1198&forceview=1

The course's public lesson links describe the following letter-viewing areas:

| Lesson item | What the vendor's course page says |
| --- | --- |
| صفحه مشخصات و جزئیات نامه | General information about the letter |
| مشاهده محتوا (متن، تصاویر) | Reading the letter content, including typed text and scanned-letter images |
| مشاهده ارجاعات | References and routing already performed, current status, footnotes and instructions, with date/time |
| مشاهده سوابق | Reviewing a letter's history without physically searching the archive |
| مشاهده اقدامات و پاسخ | Where a letter's actions and replies can be viewed |
| مشاهده امضاها | Signature viewing/validation emphasis |
| مشاهده پیوست‌ها و ضمائم | Attachments/files prepared for download and review |

Each item links onward to a vendor help page. The public course content therefore supplies a useful navigation/functional taxonomy even where the referenced help content or interactive media is not executable in a modern browser.

## Relevance to EMWAT Linux work

The public product description says the system uses Microsoft Word editing capabilities from inside Almas. That reinforces the importance of preserving the actual Almas → EMWAT → document editor → Almas workflow; a standalone Writer open/save check is not sufficient integration acceptance.

The training material suggests the following practical acceptance categories for a letter-viewing session:

1. Open a letter and inspect its general metadata.
2. Inspect typed content and scanned/image content.
3. Inspect references/routing and current status.
4. Inspect chronological history.
5. Inspect actions and replies.
6. Inspect signature display/validation.
7. Inspect attachments independently.

For EMWAT's current engineering work, the most directly relevant categories are:
- Word/Writer content and image rendering.
- Signature-image and signature-metadata preservation.
- Letter metadata/field placement.
- Read-only viewing versus explicit editing.
- Document and attachment isolation.
- Round-trip save/return behavior.

The course material does **not** reveal the internal WordConfig schema, exact DOCX field names, COM property mapping, signature serialization format, or the mapping of signData and letterImages. Those still require native binary/code evidence and a matching sanitized document/template fixture.

## Limitations and next evidence step

- The vendor demo request page was inspected, but not submitted.
- The online-learning course page and its topic descriptions were readable without an authenticated session during this inspection.
- The 12:16 lesson launcher is an HTML wrapper around a Flash SWF. The SWF was not executed; modern-browser playback is not assumed.
- No live application login, write operation, signature operation, or customer data was accessed.
- The public product page is descriptive and has no visible build/version identifier; treat it as product-level rather than version-specific evidence.

**Best next step for a hands-on demo:** request the Almas Gam correspondence-system demo from Gamelectronics using its official form, selecting “اتوماسیون اداری الماس” and “سیستم مدیریت مکاتبات”. Ask for a browser-accessible demo account or a current demonstration package, the product/plugin version, and a short demonstration covering letter opening, Word editing, signature display, attachments, and save/return. Do not treat the old Flash training assets as a substitute for that current demo.

## Source URLs

1. https://www.gamelectronics.com/fa/demo
2. https://www.gamelectronics.com/fa/product/اتوماسیون-اداری/سیستم-اتوماسیون-اداری-الماس-گام/
3. https://onlinelearning.gamelectronics.com/course/view.php?id=11
4. https://onlinelearning.gamelectronics.com/mod/resource/view.php?id=1188&forceview=1
5. https://onlinelearning.gamelectronics.com/mod/url/view.php?id=1190&forceview=1
6. https://onlinelearning.gamelectronics.com/mod/url/view.php?id=1191&forceview=1
7. https://onlinelearning.gamelectronics.com/mod/url/view.php?id=1192&forceview=1
8. https://onlinelearning.gamelectronics.com/mod/url/view.php?id=1193&forceview=1
9. https://onlinelearning.gamelectronics.com/mod/url/view.php?id=1194&forceview=1
10. https://onlinelearning.gamelectronics.com/mod/url/view.php?id=1195&forceview=1
11. https://onlinelearning.gamelectronics.com/mod/url/view.php?id=1196&forceview=1
