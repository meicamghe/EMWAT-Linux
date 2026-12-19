# Vendor public evidence and Almas Gam demo entry points — 2026-12-16

## Scope and evidence standard

This note records public information published on Gamelectronics' own domains. It is product/vendor context, not proof that a particular customer tenant has a given configuration, that EMWAT is officially supported on Linux, or that a public demo is equivalent to a production instance.

Do not add customer tenant URLs, credentials, private documents, or customer-specific configuration to this note.

## Official product information

Primary vendor pages:

- Company homepage: https://www.gamelectronics.com/fa/
- Office automation product category: https://www.gamelectronics.com/fa/product/%D8%A7%D8%AA%D9%88%D9%85%D8%A7%D8%B3%DB%8C%D9%88%D9%86-%D8%A7%D8%AF%D8%A7%D8%B1%DB%8C/
- Almas Gam product page: https://www.gamelectronics.com/fa/products-page/?product=almas-gam-automation
- Vendor support portal: https://www.gamelectronics.com/support/

The vendor describes Almas Gam office automation as having two distinct editions:
- LAN edition for smaller organizations;
- Web edition for larger and geographically distributed organizations.

The vendor's public product material describes capabilities including correspondence/letter management, workflow automation based on the WFMC standard, electronic archive management (GDMS), meetings and resolutions, correspondence dispatch, and automatic letter numbering.

The public product pages are descriptive marketing/product material. They do not specify the user's tenant version, enabled modules, exact server configuration, Word template mapping, or EMWAT client compatibility policy.

## Official demo discovered

The vendor's own e-learning domain publishes a course titled **«دموی اتوماسیون اداری الماس گام»**:

- Demo course category: https://onlinelearning.gamelectronics.com/course/index.php?categoryid=1
- Direct course page: https://onlinelearning.gamelectronics.com/course/view.php?id=11
- Course activity: https://onlinelearning.gamelectronics.com/mod/resource/view.php?id=1188

The category page labels the course **free**. The course page exposes a demonstration section titled **«ورود به کارتابل اصلی و مشاهده نامه»** and lists activities/materials for:
- opening a letter and becoming familiar with its parts (listed video duration: 12:16);
- letter details;
- viewing text and images;
- references;
- history;
- actions and responses;
- signatures;
- attachments and appendices;
- a practice activity and a quiz.

The course page itself returns HTTP 200 and exposes its course outline without an authenticated browser session. However, the page also shows account/login navigation and marks some resources as student activities. Anonymous access to the actual video/resource payload and completion of the demo were not conclusively verified. Therefore describe this as an official free demo/training course entry point, not as a confirmed unrestricted live Almas application sandbox.

## Demo request route

The vendor's call-to-action resolves to the direct official page: https://www.gamelectronics.com/fa/demo/. The page is titled **«درخواست دموی محصولات و خدمات»** and states that the user should submit a request through its form; vendor staff will send the relevant product demo or contact the requester. The scraped page exposed the explanatory text but not the actual form controls, so form submission and product-specific selection were not verified. Use this direct page to request an Almas Gam demo. Do not invent demo credentials or infer an application URL from the training course.

## Linux support boundary

The vendor's public product pages describe the product editions and capabilities. Public references to Linux-related services elsewhere on the vendor site are not, by themselves, evidence of official support for the EMWAT desktop client/plugin on Linux. Keep Linux EMWAT compatibility as an independently tested project claim unless the vendor provides a direct written compatibility statement.

## Relationship to EMWAT reverse-engineering evidence

This vendor note is complementary to, and must not replace, the binary/code evidence already recorded in:
- `TDOCUMENTCPROPERTY-PRODUCER-AND-GENERIC-METHOD-SEMANTICS-2026-12-08.md`
- `TWORDVIEWER-FIELD-DICTIONARY-LIFECYCLE-2026-12-08.md`
- `TWORDVIEWER-DOCUMENT-PROPERTY-MAP-CONSUMERS-2026-12-08.md`
- `WORD-LETTERIMAGES-AND-SIGNDATA-NATIVE-TRACE-2026-12-12.md`
- `WORD-SIGNATURE-IMAGE-PIPELINE-TRACE-2026-12-10.md`

The public demo's module outline can help identify useful scenarios to inspect (letter body, text/images, references, history, actions, signatures, attachments). It does not disclose the binary serialization, exact Word field names, Document Property index semantics, or Writer/UNO destinations. Those mappings still require direct source/binary evidence and a matching sanitized fixture.

## Verification record

Checked on 2026-12-16:
- Vendor homepage and product-category page were fetched from `gamelectronics.com`.
- Demo course category and direct course page were fetched from `onlinelearning.gamelectronics.com`.
- The course outline and listed activities were visible in the fetched page.
- Actual anonymous playback/download of the 12:16 video and unrestricted live application access were not verified.
