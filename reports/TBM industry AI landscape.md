# TBM industry AI landscape: who does what, and is the CEO's plan viable?

*Researched 3 Dec 2026. Companion to [TBM AI vision demo research.md](TBM%20AI%20vision%20demo%20research.md).*

**Sources used:** web and trade press (Tire Technology International, European Rubber Journal, Tyrepress, Tyre Trends, Autocar Pro), company press releases and annual reports, vendor product pages and PDFs, patents (USPTO / Google Patents), research papers (OpenAlex, arXiv, MDPI, Nature, Springer OA), LinkedIn post search (logged-in browser), Medium and Quora.

**Not used, and why:**
- **Google Scholar and Roboflow Universe:** both showed bot-check pages. I did not bypass them and used OpenAlex and direct web search instead.
- **Sci-Hub:** it distributes copyrighted papers without permission. Every paper cited here is open access or summarised from its public abstract.

**Reliability labels:** **[Primary]** = company or vendor's own statement, patent, or paper. **[Trade]** = trade press. **[Vendor claim]** = marketing, unverified. **[Weak]** = aggregator or blog.

---

## 1. Executive summary

1. **Every major tire maker builds tires on TBMs.** There is no other way to build a radial tire. MRF, CEAT, Apollo, JK, Bridgestone, Michelin, Goodyear, Continental, Pirelli, Hankook, Nexen, Sumitomo, Yokohama, Sailun and Linglong all run 1-stage or 2-stage TBMs, mostly supplied by **VMI (Netherlands, TKH Group)**, **Mesnac (China)**, Bartell, HF/Mitsubishi, or built in-house (Bridgestone, Michelin).
2. **Where AI is actually deployed at the TBM today:**
   - **Splice and position inspection** with vision, laser, or both: Mesnac PRO-VIS, Erhardt+Leimer EDS2/EL.SPLICE, Fraunhofer SpliceChecker, DataVision GT-SCAN.
   - **Foreign-object detection** with AI on cameras: VMI MAXX, 2024.
   - **ML on machine sensor data** to predict and correct bad splices and uniformity: Bridgestone EXAMATION and its splice-ML patent, VMI, Kalypso/Rockwell, Pirelli.
   - **Component presence and centering checks:** DataVision, Mesnac, Roboflow (marketing).
3. **Most published, deployed tire AI is NOT at the TBM.** It sits at **final inspection**: X-ray, shearography and surface checks at Hankook, Nexen, Michelin, Prometeon, Continental and DeepSight/Intel. It also shows up in **mixing and extrusion process control** (CEAT IntellAIMix, Apollo extrusion APC).
   - So **AI vision at the TBM is still a gap and an opportunity.** Even CEAT, the world's first tire Lighthouse, says its computer-vision pilots "need more data cycles before the accuracy justifies scaling."
4. **Verdict on the CEO's four defects:**

| CEO use case | Viable? | Evidence that industry does it | Notes |
|---|---|---|---|
| Ply overlap / splice | ✅ **Yes, highest-value** | Mesnac PRO-VIS (camera, no laser), E+L, Fraunhofer, DataVision GT-SCAN, VMI, Bridgestone patent | Production systems measure **geometry**. AI is added for robustness and prediction. |
| Misalignment / centering | ✅ **Yes** | Mesnac "all components centring & width control", E+L EDS2, DataVision "width, centering", Delta SCARA vision | Classical vision plus a reference does this well. Easiest to demo with mm output. |
| Missing component | ✅ **Yes** | DataVision "component presence", Roboflow (claim) | Detector plus a recipe rule. |
| Improper assembly | ⚠️ **Partly** | No vendor sells it as one product. It is covered by presence + position + splice checks combined. | Define it as "wrong sequence or wrong position", not a standalone AI. |

5. **New use cases worth proposing**, all evidenced at real companies: **foreign-object detection** (VMI), **green-tire splice/runout check after the build** (DataVision GT-SCAN, Mesnac), **predictive splice/uniformity ML from TBM sensor data** (Bridgestone, Kalypso), **material/label verification** (DataVision EPIC), **TBM stop-reason video and green-tire counting** (Fabrico), **operator SOP/cycle analytics** (vendors exist, little tire-specific proof), and **AI at X-ray/shearography inspection** (Hankook, Nexen, Michelin).

---

## 2. Company by company

### Indian tire makers

| Company | AI/vision evidence | What they do | Source quality |
|---|---|---|---|
| **CEAT** (RPG) | **Halol plant: world's first tire WEF Lighthouse (Jan 2023). Chennai plant: second Lighthouse (Jan 2025).** | Chennai: cycle time −18%, operating cost −31%, dispatch turnaround −54%, labour productivity +25%. **IntellAIMix** (AI in mixing; ~20% throughput gain at one plant). **Gaussian-process regression on ~60 variables to predict extrusion dimensions.** "Computer vision spots tyre flaws automatically." Predictive press-leak models; agentic AI chatbots for engineers. ~10% of capex on tech since 2021. Execs: "dozens of narrow, specific use cases" and CV pilots "need more data cycles." | [Primary] [CEAT press release](https://www.ceat.com/content/dam/ceat/media/press-releases/Chennai_Lighthouse.pdf); [Trade] [Business Standard](https://www.business-standard.com/companies/news/ceat-chennai-unit-enters-elite-league-of-wef-s-lighthouse-network-125012101297_1.html), [Autocar Pro](https://www.autocarpro.in/news/ceat-aims-for-lighthouse-certification-for-chennai-plant-116328), [Tyrepress](https://www.tyrepress.com/2023/01/ceat-plant-named-a-wef-lighthouse/), [FE Futech](https://futech.financialexpressb2b.com/news/ceat-tyres-deploys-ai-agents-logs-major-productivity-gains), [carbike360](https://www.carbike360.com/news/ceat-tyres-revolutionizes-manufacturing-with-machine-learning-slashes-defects-and-waste) |
| **Apollo Tyres** | Dedicated **AI Innovation Unit**; in-house **AMES** MES at all major plants | **AI-driven closed-loop extrusion control (APC) on AWS** for first-time-right treads. AI credited with better uniformity, dimensional stability and first-time-right in curing. AI power bidding (>₹1 cr saved in 3 months). **Saturn F-1 innovation hub asked startups for green-tyre uniformity detection and CV/robotics to automate tyre building** (open problem, not solved). Its digital head calls the strategy "AI-first" (LinkedIn/ETAuto panel). | [Primary] [AWS blog](https://aws.amazon.com/blogs/industries/how-apollo-tyres-uses-ai-driven-apc-for-first-time-right-tyre-extrusion/); [Trade] [Autocar Pro](https://www.autocarpro.in/news/apollo-tyres-to-scale-ai-digital-tools-across-manufacturing-plants-133444); [Primary] [T-Hub challenge](https://programs.t-hub.co/apollotyres-saturnf1/) |
| **JK Tyre** | Digital & Analytics CoE (~70 engineers and data scientists); Altizon Datonis IIoT platform | Mostly IoT and maintenance (downtime, energy). **No public CV-at-TBM evidence.** | [Trade] [Autocar Pro](https://www.autocarpro.in/news/ai-and-data-science-jk-tyres-strategy-for-enhanced-operations--124782), [PRWeb](https://www.prweb.com/releases/jk-tyre-implements-altizon-s-datonis-manufacturing-intelligence-platform-to-drive-enterprise-digital-transformation-817444685.html) |
| **MRF** | Annual reports and BRSR show ISO/IATF certifications only | **No public AI/CV disclosure.** MRF is famously secretive about its manufacturing. | [Primary] [MRF AR 2024-25](https://www.mrftyres.com/downloads/Annual-Report-2024-25.pdf) |
| **BKT** | Digital transformation head talks about "closed-loop, intelligent automation to reduce the cost of poor quality" | No specifics published. | [LinkedIn] ETAuto IIOTM panel post |
| **Bridgestone India / TVS Eurogrip** | No public specifics. A PwC India tyre-industry roadmap signed by JK/Bridgestone/Apollo leaders lists "AI-led image analytics for quality inspection" as a goal. | — | [Primary] [PwC Viksit Bharat tyre roadmap](https://www.pwc.in/assets/pdfs/viksit-bharat-2047-vision-roadmap-indian-tyre-industry.pdf) |

**India takeaway:** Indian leaders (CEAT, Apollo) have done well with **process AI** (mixing, extrusion, curing, logistics). **CV at the TBM is openly listed as unsolved** (Apollo's startup call, CEAT's "pilots need more data cycles"). A focused TBM vision product fits that gap exactly.

### Global tire makers

| Company | AI/vision at or near the TBM | Other AI | Source |
|---|---|---|---|
| **Bridgestone** | **EXAMATION (2016):** AI-controlled building system measuring **~480 quality points per tire**, real-time automatic control, **>15% better uniformity**, ~2× productivity; rolled out from Hikone (JP) to Hungary and Russia. **Patent US 12,090,718 "Machine learning for splice improvement":** TBM sensor values → matrix → **neural network predicts splice-tolerance metric** → auto-adjusts equipment parameters. Inputs include splice deviation from the centreline and slope derivatives. | — | [Primary] [Bridgestone news](https://www.bridgestone.com/corporate/news/2016061301.html), [ERJ](https://www.european-rubber-journal.com/article/2063786/bridgestone-develops-ai-based-manufacturing-system), [US12090718](https://patents.google.com/patent/US12090718) |
| **Michelin** | **Shenyang plant: WEF Lighthouse (Jan 2026)**, "over 30 digital solutions using AI, machine vision and big data". | **IRIS:** in-house AI-augmented end-of-line visual inspection machine (20+ patents) (MIT Sloan ME). **TreadVision (2026):** vision-AI classification of shearography for retreads. Rockwell partnership for data acquisition. | [Trade] [Xinhua Silk Road](https://en.imsilkroad.com/p/349326.html), [WEF](https://www.weforum.org/press/2026/01/global-lighthouse-network-recognizes-23-new-sites-launches-ai-platform-for-industrial-transformation/), [MIT Sloan ME](https://www.mitsloanme.com/?p=10280), [Modern Tire Dealer](https://www.moderntiredealer.com/commercial-business/article/55365224/michelin-unveils-treadvision) |
| **Continental** | Autonomous robots move green tires from building to curing. | "Machine vision, image processing and AI are increasingly important pillars." Vision compares sidewall lettering to the design; X-ray of internal structure; uniformity/geometry checks. | [Trade] [TTI "Seeing sense"](https://www.tiretechnologyinternational.com/news/machine-vision-inspection/feature-seeing-sense.html) |
| **Pirelli** | **Total Efficiency 4.0** (with Politecnico di Milano) at Settimo Torinese: defect isolation → classification → **defect prediction** → **reinforcement learning** for process control. **Real-time predictive quality model per tire**, moving toward prescriptive. | AI quality control in the annual report. | [Primary] [Pirelli](https://corporate.pirelli.com/corporate/en-ww/investors/the-editorial-project-2022/ai-pirelli), [AIRI slides](https://www.airi.it/wp-content/uploads/2019/05/Airi-Pirelli-Petecchi-Intelligenza-Artificiale-algoritmi-predittivi-Giornata-Innovazione-2019.pdf), [PoliMi thesis](https://www.politesi.polimi.it/handle/10589/147379) |
| **Hankook** | — | **AI on interferometer (shearography) inspection** with KAIST, Geumsan plant (2020); planned extension to X-ray and visual. | [Trade] [ERJ](https://www.european-rubber-journal.com/article/2069516/technology-hankook-using-ai-for-tire-inspections), [Tyrepress](https://www.tyrepress.com/2020/04/hankook-introduces-ai-for-smarter-tyre-inspection/) |
| **Nexen** | — | **AI on X-ray + laser shearography**, "reproducibility up to 99.96%", with **Neurocle (AutoML)** + PDS. **MLOps cut model build time from 6–12 months to ~2 days.** | [Trade] [TTI](https://www.tiretechnologyinternational.com/news/intelligent-tire-technology/nexen-tire-uses-ai-for-tire-inspection.html), [ERJ](https://www.european-rubber-journal.com/article/2096225/nexen-expands-ai-application-to-tire-inspection) |
| **Prometeon** (ex-Pirelli truck) | — | Automated final-inspection anomaly classification with **Rockwell + Tekna** (Sept 2026). | [Trade] [Tyrepress](https://www.tyrepress.com/2026/09/prometeon-adopts-automated-tyre-inspection-system/) |
| **Sailun** | — | Released a **tire X-ray defect dataset (1,054 images)** for research; YOLOv8 + classical features. | [Primary] [arXiv 2402.18527](https://arxiv.org/pdf/2402.18527) |
| **Unnamed "leading" tire makers** | — | **DeepSight + Intel OpenVINO:** >99.9% detection accuracy, <1 s per tire (China). **deepsense.ai:** pixel-level surface-defect segmentation at final inspection (Europe). | [Vendor] [Intel](https://www.intel.com/content/www/us/en/customer-spotlight/stories/deep-sight-defect-detection.html), [deepsense.ai](https://deepsense.ai/case-studies/quality-assurance-for-automated-defect-detection-in-tire-manufacturing/) |
| Goodyear, Sumitomo, Yokohama, Linglong, Toyo | Only aggregator claims ("uses AI for defect detection") | — | [Weak] Unverified. Not cited as fact. |

### TBM makers and inspection vendors (the most relevant group for us)

| Vendor | Product | Tech | What it detects | Source |
|---|---|---|---|---|
| **VMI** (TKH) | **MAXX TBM: Foreign Object Detection (2024)** | High-res camera (Chromasens/LMI) + **"superfast AI algorithm"**; shows the defect on the HMI; auto-removal cycle; retrofittable | Plastic liner, wood chips, particles on tread | [Primary] [TKH](https://www.tkhgroup.com/news/vmi-introduces-ai-generated-algorithm-for-foreign-object-detection) |
| VMI | Splice/process AI | Contactless length measurement + **"AI-based real-time splice adjustment"**; breaker positioning for "perfect splices"; "Smart Run Empty" | Splice quality, material waste | [Primary] [VMI CEO in ERJ](https://www.european-rubber-journal.com/files/assets/documents/2151760/33%20&%2034%20VMI%20V4.pdf), [Tyrepress](https://www.tyrepress.com/2024/03/vmi-presents-ai-smart-tyre-building-options/) |
| **Mesnac** | **MERTC P-PRO2 TBM: PRO-VIS** | **LED lights + CCD cameras (no laser)** | **All components centring and width; all component splices; green-tyre radial run-out.** Cycle 37–42 s per PCR tire. "SMART Visual": predictive operator commands. | [Primary] [Mesnac P-PRO2](https://en.mesnac.com/225.html) (read in browser) |
| **Erhardt+Leimer** | **EDS2** tire building inspection; **EL.SPLICE**; RSI3 hole and splice | Laser triangulation on the drum; laser overlap measurement ±0.1 mm; line-scan in transmitted light | Edge position, splice area on the drum; overlap length; holes | [Primary] [E+L catalogue](https://www.erhardt-leimer.com/content/dam/erhardtandleimergmbhprogram/industries/tires-and-rubber/downloads-pdf/EL%20Tire%20industry_EN-02_02_2024_%20505431.pdf.coredownload.pdf), [E+L page](https://www.erhardt-leimer.com/gb/en/products/inspection-technology/surface-inspection-systems-for-tire-production/tire-building-inspection.html) |
| **Fraunhofer IIS** | **SpliceChecker** | Light-section height profiles, up to 120 m/min; no reference data needed | Overlap vs open splice across the full width | [Primary] [Fraunhofer](https://iis.fraunhofer.de/en/ff/zfp/products/splicechecker.html) |
| **DataVision** | **GT-SCAN**, EPIC, "Agnostic AI defect detection" | Multi-sensor + deep-learning plugins on legacy 2D cameras | **Building:** width, centering & splice check; **component presence**; **foreign bodies**; green-tire splice check. **Mixing:** chemical label inspection. **Semi-finishing:** splice check, calender anomaly detection, cut angle. | [Primary] [DataVision tire](https://www.datavision.software/tire) |
| **Steelastic** | Assurance Series | 3D vision / laser | Belt splice height, angle, open splice | [Trade] [Vision Systems Design](https://www.vision-systems.com/factory/article/16736797/automotive-steel-belts-checked-by-3d-vision) |
| **Delta Electronics** | Tire cord splicing system | SCARA robot + vision | Reads ply edge profiles, computes X/Y/θ correction | [Primary] [Delta](https://www.deltaww.com/en-US/solutions/vehicle-part-industry-automatic-tire-cord-splicing-system) |
| **OI-SMART (光图智能, China)** | "Tire Building Machine BT Splice inspection" | AI vision (LinkedIn post, Nov 2026) | Belt-tread splice | [LinkedIn] vendor post, no details |
| **Kalypso** (Rockwell) | Splice optimisation ML | Predicts bad splices, prescribes pressure/offset settings | Claims −30% scrap/rework, +550k tires/yr | [Vendor claim] [Kalypso](https://kalypso.com/industries/industrial-high-tech/tire-manufacturers) |
| **Roboflow** | Tire defect AI | Generic CV platform | Claims splice placement and component position at the building machine | [Vendor claim] [Roboflow](https://roboflow.com/ai/tire-defect-detection) |
| **Fabrico** | OEE camera add-on | Video counting, stop-reason video | **TBM short stops (splices, bead loading)**, green-tire buffer counting | [Vendor] [Fabrico blog](https://www.fabrico.io/blog/computer-vision-for-tire-and-rubber-manufacturing/) |
| Intelgic, YAFE | SOP tracking, cycle time | Overhead cameras, step timing | Generic assembly, not tire-specific | [Vendor claim] [Intelgic](https://intelgic.com/ai-assembly-line-monitoring-computer-vision), [YAFE](https://www.yafe.io/sop-tracking/) |

**Key insight:** Mesnac ships **camera-only** (no laser) splice, centring and width control on its production TBMs. That proves **a 2D camera is industrially enough** for the CEO's splice and misalignment use cases, so our webcam demo is a faithful miniature of a real product category.

---

## 3. What the research papers say (open access)

| Paper | What | Relevance |
|---|---|---|
| **"Deep learning for automated visual inspection of uncured rubber"**, MIT thesis 2018 ([DSpace](https://dspace.mit.edu/handle/1721.1/118694)) | Camera images of **uncured (green) tire tread assemblies**, data-driven inspection | **Closest academic match to green-tire building inspection** |
| Kuric et al., *Sensors* 2021 ([MDPI](https://www.mdpi.com/1424-8220/21/21/7073)) | Camera + laser on sidewalls: **unsupervised clustering finds anomalies, then VGG-16 classifies them**. Notes that "real-life applications are not very common". | Same hybrid idea as ours: unsupervised first, then classify |
| Anomaly segmentation on tire depth images, *Appl. Sci.* 2021 ([MDPI](https://www.mdpi.com/2076-3417/11/21/10376)) | 16-bit depth images; segmentation of vent spew; +7% mIoU via image stacking | Shows depth/laser data plus DL works |
| Two-stage multimodal DL for tire surface defects + severity, *J. Intell. Manuf.* 2024 ([Springer OA](https://link.springer.com/article/10.1007/s10845-024-02378-3)) | Stereo-photometric cameras; instance segmentation then severity classification; **F1 0.70–0.89 by zone** | Realistic accuracy expectations on real tires |
| Defect Detection in Tire X-Ray Images (Sailun data), 2024 ([arXiv](https://arxiv.org/pdf/2402.18527)) | Classical texture features + RF vs YOLOv8 | X-ray baseline |
| GAN-based unsupervised tire X-ray defects, *Sensors* 2021 ([MDPI](https://www.mdpi.com/1424-8220/21/20/6773)) | Learns from defect-free tires only | Supports the "train on good only" approach |
| Tire Defect Detection Using FCN, *IEEE Access* 2019 ([IEEE OA](https://ieeexplore.ieee.org/document/8678643)) | Segmentation on X-ray, 110 citations | Classic baseline |
| "Deep Learning for Tire Defect Detection in the Industry 4.0 Era: A Comprehensive Review", 2026 ([ACM](https://doi.org/10.1145/3829441.3829501)) | Names the key problems: **black rubber absorbs light**, the **"annotation trap"** (expert labels are expensive), the **edge "memory wall"**; proposes cloud-edge closed-loop QC | Good framing slide for the client |
| Bubble defects on tire surface with line laser + vision, *Processes* 2022 ([MDPI](https://www.mdpi.com/2227-9717/10/2/255)) | Line-laser profiling | Supports laser profiling for blisters and splices |
| Digital Tire Factory: Mahalanobis outliers, IFAC 2025 ([DOI](https://doi.org/10.1016/j.ifacol.2025.09.264)) | Multivariate drift detection on process data | Non-vision AI use case |
| **MMAD benchmark**, ICLR 2025 ([arXiv](https://arxiv.org/abs/2410.09453)) | Best multimodal LLM (GPT-4o) reaches only **74.9%** on industrial anomaly QA; humans and experts beat all models | **Don't build the demo on a chatbot/VLM.** Use dedicated anomaly models. |
| HA4M assembly action dataset, *Sci. Data* 2022 ([Nature](https://www.nature.com/articles/s41597-022-01843-z)) | 217 videos, 41 subjects, RGB-D + skeleton | Proxy data for SOP/action recognition research |

**Research gap:** I found **no open paper or dataset on green-tire splice or ply-overlap images taken on the drum.** The industry keeps this data private. This both makes it hard to demo without client data and makes it valuable to offer.

---

## 4. Cross-check of the CEO's full use-case list

| CEO requirement | Industry evidence | Viable for the product? | Viable for the 14 Dec demo? | Recommended approach (evidence-based) |
|---|---|---|---|---|
| Person/operator detection | Generic; Fabrico/Intelgic | ✅ | ✅ Easy | Pre-trained detector (RF-DETR / D-FINE, Apache-2.0) |
| Material/component detection | DataVision component presence | ✅ | ✅ | Fine-tuned detector |
| Operator tracking | Generic | ✅ | ✅ | ByteTrack (`supervision`) |
| Activity recognition / SOP sequence | **No tire-specific deployment found**; vendors claim it generically; HA4M research | ⚠️ Long-term | ❌ | Phase 2; needs client video. Start with zone/step timing, not full action recognition. |
| Drum/material segmentation (SAM 2) | Not used in vendor products | ⚠️ | Labelling tool only | Use SAM 2/3 to speed up annotation |
| **Ply overlap / misalignment** | **Strong:** Mesnac, E+L, Fraunhofer, DataVision, VMI, Bridgestone patent | ✅✅ | ✅ | Camera + geometry (edge/line measurement), anomaly heatmap as backup |
| Missing component | DataVision | ✅ | ✅ | Detector + recipe rule |
| Surface anomaly (Anomalib) | Final-inspection deployments (DeepSight, deepsense); VMI foreign objects | ✅ | ✅ | PatchCore / Dinomaly trained on good images only |
| Material label verification (PaddleOCR) | DataVision chemical label inspection; Apollo barcode traceability | ✅ | ✅ | OCR + barcode |
| SKU verification | DataVision, Apollo traceability | ✅ | ✅ | OCR/barcode against the recipe |
| Cycle-time measurement | Fabrico, MachineCDN (vendor); TBM cycle is 37–42 s (Mesnac) | ✅ | ⚠️ Needs real footage | Event engine on detections + PLC |
| Idle-time classification | Fabrico stop-reason video | ✅ | ✅ (stock video) | Zones + timers; PLC adds the reason |
| Machine-state monitoring (PLC) | Universal (VMI, Bridgestone, CEAT) | ✅ | ❌ | Roadmap slide |

**Conclusion:** the CEO's list is **viable and matches what world-class vendors sell**, especially splice/overlap, centering and component presence. Two corrections:
1. **SOP action recognition** is the least proven; nobody publicly runs it on TBMs. Pitch it as phase 2.
2. The **biggest value the industry gets is from ML on TBM sensor data plus vision** (Bridgestone EXAMATION, splice-ML patent, Kalypso). The pitch should include **"vision + PLC/sensor data → predict and correct"**, not just "camera finds defect."

---

## 5. New AI use cases (not in the CEO's list), with real-world evidence

| # | Use case | Who does it | Ease | Why propose it |
|---|---|---|---|---|
| 1 | **Foreign-object detection on tread/plies before they go onto the drum** | VMI MAXX (2024) | ★★★★ | Same anomaly-detection tech as our demo; scrap avoided per catch is obvious |
| 2 | **Green-tire post-build inspection station** (splice check, runout, visual) | DataVision GT-SCAN, Mesnac runout | ★★★ | Catches defects before curing, when the tire is still reworkable |
| 3 | **Predictive splice/uniformity ML from TBM sensor data** | Bridgestone (patent, EXAMATION), Kalypso, Pirelli | ★★ (needs PLC data) | Highest ROI in the literature: Bridgestone >15% uniformity gain; Kalypso −30% scrap (claim) |
| 4 | **Closed-loop correction** (vision measures offset → PLC adjusts servicer/applicator) | Delta SCARA vision, VMI self-adjusting processes | ★★ | Moves from "detect" to "prevent" |
| 5 | **TBM stop-reason video + green-tire buffer counting** | Fabrico | ★★★★ | Cheap, fast ROI, low risk |
| 6 | **Bead/apex inspection** (presence, orientation, 360°) | Patents (US11533441) | ★★★ | Missing or mis-seated bead is a critical defect |
| 7 | **Material/roll label + expiry/tack check** (old components lose tack → scrap) | DataVision label inspection; tire white paper on tack | ★★★★ | OCR + rules; easy |
| 8 | **AI on X-ray/shearography** | Hankook, Nexen, Michelin, Sailun | ★★★ | Proven, but a different station from the TBM |
| 9 | **Operator safety:** hand or body in the danger zone near the rotating drum, PPE | PPE vision patent; ERJ on TBM safety zones | ★★★★ | Easy with pose/person detection; strong for plant management |
| 10 | **Knowledge assistant / agentic AI for TBM troubleshooting** | CEAT (agentic chatbots with video knowledge base) | ★★★ | GenAI angle; low data need |

---

## 6. Models and approaches used in the field

| Approach | Who | Notes |
|---|---|---|
| **Geometry from laser/light-section height profiles** | Fraunhofer, E+L, Steelastic | Production standard for splice overlap in mm |
| **2D camera + classical vision (edges, width, centring)** | Mesnac PRO-VIS, Delta | Proves a camera alone works |
| **Deep learning on camera images (unspecified "AI algorithm")** | VMI FOD, DataVision plugins, DeepSight (OpenVINO) | Vendors don't publish architectures; DeepSight runs on Intel CPU via OpenVINO |
| **AutoML / MLOps platforms** | Nexen + Neurocle | Model-build time cut to days. Lesson: tooling matters as much as the model. |
| **Neural network on sensor matrices** | Bridgestone splice patent | Tabular/time-series ML, not vision |
| **Gaussian process regression** | CEAT extrusion | Small-data friendly |
| **Reinforcement learning for process control** | Pirelli | Research/pilot |
| **Unsupervised clustering → CNN classifier (VGG-16)** | Sensors 2021 paper | Same pattern as "Anomalib first, classifier later" |
| **Instance segmentation → severity classifier** | J. Intell. Manuf. 2024 | Two-stage design for final inspection |
| **YOLO-family and Faster R-CNN on X-ray** | Sailun paper, many Chinese papers | Supervised; needs labels |

The CEO's Anomalib + detector + OpenCV-geometry plan is **in line with field practice**. Upgrades are listed in the companion report: Dinomaly/AnomalyDINO, RF-DETR/D-FINE instead of AGPL YOLO.

---

## 7. Datasets: complete picture

| Dataset | Content | Licence | Use |
|---|---|---|---|
| [Zenodo tire X-ray (Shanghai Univ.)](https://zenodo.org/records/11381120) | 1,905 X-ray images, 4 defect classes incl. "open" | Check the record | X-ray demo / slide |
| [Sailun X-ray](https://arxiv.org/pdf/2402.18527) | 1,054 X-rays | Stated public, check | X-ray |
| [Kaggle Tyre Quality](https://www.kaggle.com/datasets/warcoder/tyre-quality-classification) | 1,854 finished-tire photos, good/defective | Kaggle terms | Texture pre-training |
| [Roboflow tyre defect sets](https://universe.roboflow.com/yolo-3tbbw/tyre-defect-detection-mmzzm) | Used-tire cracks, bulges | Mostly CC BY | Weak match |
| **[VisA](https://registry.opendata.aws/visa/)** | 10,821 images, 12 industrial classes | **CC BY 4.0, commercial OK** | **Use this instead of MVTec for anything client-facing** |
| [MVTec AD / AD 2 / LOCO](https://www.mvtec.com/company/research/datasets/mvtec-ad) | Standard anomaly benchmarks | **CC BY-NC-SA, non-commercial** | Internal learning only |
| [HA4M](https://www.nature.com/articles/s41597-022-01843-z) | Assembly action videos (RGB-D, skeleton) | Check | SOP research |
| Stock video | Motion Elements / Storyblocks / Getty TBM clips | Paid licence | Operator/idle demo |
| **Own mock-up drum** (recommended) | You control the defects | Yours | **Main demo dataset** |

**No public green-tire/drum splice dataset exists.** Confirmed across OpenAlex, web, Roboflow and LinkedIn searches.

---

## 8. What this means for the 14 Dec pitch

1. **Open with the industry proof:** "VMI, Mesnac, E+L, Fraunhofer, Bridgestone and DataVision all inspect splices, centring and components at the TBM. Mesnac does it with cameras only. We bring the same capability as a retrofittable AI layer for *your* existing machines."
2. **Indian context:** CEAT (two Lighthouses) and Apollo (AI Innovation Unit) have led with process AI. Apollo publicly asked startups for CV-based tyre-building automation. **TBM vision is an open gap in Indian plants.**
3. **Demo:** mock drum → splice gap/overlap + misalignment (mm) + missing component + anomaly heatmap (foreign object). Covers the CEO's three strongest use cases plus VMI-style foreign-object detection.
4. **Roadmap slide:** phase 2 adds PLC/sensor data for splice prediction (Bridgestone-style); phase 3 adds operator SOP/cycle analytics and safety zones.
5. **Questions for the client:** TBM make (VMI/Mesnac/other)? Already have PRO-VIS / E+L / laser splice checks? What does "CLITA" mean? Top scrap reasons? Is PLC/OPC-UA access possible? Inspection during or after the build?

---

### Research limits
- **Not publicly disclosed:** MRF, JK, BKT, Goodyear, Sumitomo, Yokohama and Linglong TBM-AI specifics. Claims about them come only from aggregators and are excluded as facts.
- **Vendor accuracy figures** (99.9%, 99.96%, −30% scrap) are unverified marketing or company claims.
- **Michelin "IRIS"** details come only from secondary sources (MIT Sloan ME, TTI digital edition).
- Google Scholar and Roboflow Universe blocked automated access; LinkedIn content search returned few tire-specific posts.
