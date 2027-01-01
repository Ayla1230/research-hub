"""Exam preparation: a starter bank of essay questions, question prediction, analysis and practice feedback.

Everything works without an AI key (rule-based templates and keyword coverage); with the AI assistant set
up in Settings the prediction, analysis and feedback become specific to the question.
The starter questions are original wording on standard research-methods topics.
"""
from __future__ import annotations

import re
from collections import Counter

from . import topic as topic_mod

# (folder, difficulty, question, answer outline)
SEED = [
    ("研究設計", "medium", "研究者若想主張「X 造成 Y」，需要滿足哪些條件？橫斷面問卷資料為何難以支持因果推論？請說明可行的補強設計。",
     "1. 因果三要件：共變、時間先後、排除替代解釋；再加上解釋機制（中介）\n2. 橫斷面的限制：無法確立時序、同源偏誤、反向因果\n3. 補強：分時點／縱貫、多來源資料、實驗或準實驗、控制變數與穩健性分析\n4. 結論：方法要能回答研究問題"),
    ("研究設計", "medium", "請說明投稿前應自我檢核的研究設計問題，並各舉一個常見缺失。",
     "1. 問題與資料的時間、因果邏輯是否相符\n2. 樣本與程序是否適合\n3. 構念定義與測量效度\n4. 控制變數與中介的理論依據\n5. 誠實評估限制並以其他研究補強\n每點各舉一例"),
    ("方法契合", "hard", "何謂方法契合（methodological fit）？請依理論發展成熟度（新生、中間、成熟）說明適合的研究問題、資料型態與分析方法。",
     "1. 定義：研究問題、既有文獻、研究設計與理論貢獻之間的內部一致性（Edmondson & McManus, 2007）\n2. 新生理論：開放式問題、質性資料、歸納找型態\n3. 中間理論：提出新構念間關係、質量並用\n4. 成熟理論：聚焦假設、量化資料、統計檢定\n5. 不契合的後果與例子"),
    ("方法契合", "medium", "若研究主題的既有理論仍在萌芽階段，研究者卻直接發放大樣本問卷檢驗假設，可能產生哪些問題？應如何調整？",
     "1. 問題：構念未明、量表缺乏效度、假設缺乏依據，結果難以解釋\n2. 調整：先以訪談／觀察歸納構念與機制，再發展量表\n3. 連結方法契合的對角線概念"),
    ("共同方法變異", "medium", "何謂共同方法變異（CMV）？請說明其來源，以及事前程序控制與事後統計控制的做法與限制。",
     "1. 定義：由測量方法而非構念造成的變異\n2. 來源：同一評量者、題項特性、題項情境、測量情境\n3. 程序控制：不同來源、時間／心理／方法分離、匿名、降低評價顧慮、改善題項\n4. 統計控制：Harman 單因子（限制大）、未測量潛在方法因子、標記變數\n5. 結論：程序優先於統計"),
    ("共同方法變異", "easy", "為什麼自變數與依變數都由同一位受訪者在同一時間填答會有問題？請提出兩種改善設計。",
     "1. 同源偏誤使相關被高估或低估\n2. 一致性動機、社會期許、情緒狀態\n3. 改善：主管評／客觀資料、分時點測量\n4. 各自的成本與限制"),
    ("控制變數", "medium", "研究者常「把手邊有的控制變數全部放進模型」。請說明這種做法的問題，以及選擇與報告控制變數的原則。",
     "1. 問題：降低檢定力、改變係數意義、可能控制掉部分機制、結果難以複製\n2. 選擇原則：與 Y 有理論關聯、與 X 有關聯、不是核心機制的一部分\n3. 報告：說明納入理由、如何測量、提供敘述統計與相關、比較有無控制變數的結果（Becker, 2005）"),
    ("控制變數", "hard", "何謂「無效的控制變數」（impotent control variables）？納入與自變數、依變數皆無關的控制變數會造成什麼影響？",
     "1. 定義：與依變數無關的控制變數\n2. 影響：耗損自由度、降低檢定力、增加型二錯誤\n3. 若控制變數其實是中介的一部分會低估效果\n4. 建議：理論依據＋有無控制的結果並陳"),
    ("量表", "medium", "研究者改編既有量表時常見哪些做法？各自需要提供哪些效度證據？",
     "1. 改編類型：翻譯、縮短、事後刪題、改反應尺度、改措辭、改指稱對象（自評→他評、個人→群體）\n2. 翻譯：回譯＋測量恆等性\n3. 縮短：理論與實證兼顧選題、透明報告\n4. 事後刪題：原則上避免\n5. 指稱對象改變：CFA／多層次 CFA\n6. 結論：透明報告並附效度證據（Heggestad et al., 2019）"),
    ("量表", "easy", "請說明構念定義不清時常見的 jingle 與 jangle 謬誤，並舉例說明其對研究累積的影響。",
     "1. jingle：同名不同義\n2. jangle：異名同義\n3. 影響：文獻無法比較、構念增生\n4. 對策：先定義再測量，檢驗區辨效度"),
    ("質性研究", "medium", "請說明 Gioia 方法的資料結構（一階概念、二階主題、彙總構面），以及它如何提升質性研究的嚴謹性。",
     "1. 一階：受訪者用語\n2. 二階：研究者的理論性主題\n3. 彙總構面\n4. 資料結構圖呈現由資料到理論的推演\n5. 再發展成動態的紮根模型\n6. 嚴謹性：可追溯、兼顧受訪者聲音與理論"),
    ("質性研究", "medium", "主題分析（thematic analysis）如何達到可信賴性（trustworthiness）？請依可信性、可遷移性、可靠性與可確認性說明。",
     "1. 可信性：長期投入、三角檢證、成員檢核\n2. 可遷移性：厚實描述\n3. 可靠性：過程可稽核\n4. 可確認性：反思、稽核軌跡\n5. 對應主題分析六階段的具體做法（Nowell et al., 2017）"),
    ("質性研究", "hard", "面對重大社會挑戰（grand challenges）這類複雜議題，為何歸納式方法特別合適？請說明其貢獻與限制。",
     "1. 議題特性：複雜、不確定、跨層次\n2. 既有理論不足以解釋，需要從現象歸納\n3. 貢獻：新構念、過程與機制\n4. 限制：可類推性、研究者主觀\n5. 嚴謹性的確保方式"),
    ("混合方法", "medium", "何謂三角檢證（triangulation）？請說明混合方法研究設計的類型與適用時機。",
     "1. 三角檢證：以不同資料、方法、研究者、理論交叉驗證\n2. 設計：聚合式、解釋性序列（量→質）、探索性序列（質→量）\n3. 選擇依據：研究目的、時序、權重、整合點\n4. 挑戰：資源、結果不一致時的處理"),
    ("論文寫作", "medium", "請以 5C（Common ground、Complication、Concern、Course of action、Contribution）說明一篇論文的緒論如何說出有吸引力的故事。",
     "1. Common ground：讀者已同意的共識\n2. Complication：缺口、問題或謎題\n3. Concern：為什麼重要\n4. Course of action：本研究怎麼做\n5. Contribution：對理論與實務的貢獻\n6. 以自己的題目示範（Lange & Pfarrer, 2017）"),
    ("論文寫作", "medium", "一篇好的緒論（Introduction）應回答哪三個問題？請說明每個問題要交代的內容，並以你的研究題目示範。",
     "1. Who cares？研究主題與問題是什麼，為何在理論與實務上重要（可用趨勢或引用開場）\n2. What do we know / what don't we know / so what？既有研究知道什麼、尚未解決什麼、為何值得關注\n3. What will we learn？本研究如何改變、挑戰或推進學界的理解\n4. 以自己的題目逐一示範\n5. 結論：三者要串成一條連貫的故事線（Grant & Pollock, 2011）"),
    ("論文寫作", "hard", "請比較問題化文獻（problematizing the field）的三種策略：不完整性、不足性與不相容性，說明各自的風險，以及為何不足性常被視為較佳的策略。",
     "1. 不完整性（incompleteness）：既有研究尚未充分探討，需補充；風險是貢獻顯得微小或顯而易見\n2. 不足性（inadequacy）：既有研究忽略重要觀點，解釋不充分；承認既有成果又說明為何需要重新檢視\n3. 不相容性（incommensurability）：既有理解根本錯誤；風險是引起爭論與反彈\n4. 為何不足性較佳：尊重既有研究，同時指出被忽略的關鍵觀點\n5. 舉例（Locke & Golden-Biddle, 1997）"),
    ("論文寫作", "medium", "審稿人最常指出緒論的三種錯誤是什麼？請說明每一種的表現，以及如何避免。",
     "1. 未能激發動機與問題化文獻（約 60%）：只說填補缺口或首次研究，沒回答 So what；應聚焦問題、謎題與矛盾\n2. 缺乏焦點（約 45%）：緒論太長、理論框架過多、只列章節順序；應建立研究論證、故事線連貫\n3. 過度承諾（約 14%）：宣稱的貢獻大於研究能支持的內容；應清楚提出真正受支持的貢獻\n4. 避免方式：記住研究初衷，反覆重寫"),
    ("論文寫作", "easy", "什麼是「建立共識」與「改變共識」兩種貢獻？請各舉一例說明研究如何預告其貢獻。",
     "1. 改變共識（consensus shifting）：挑戰學界廣泛接受的假設，並說明對後續研究的影響\n2. 建立共識（consensus creation）：文獻意見分歧時，釐清爭論界線或解決分歧\n3. 各舉一例\n4. 提醒：存在研究缺口不代表研究有趣或有價值"),
    ("論文寫作", "hard", "撰寫假設時，可以用哪三種論證來源支持假設？請說明三者如何互相配合，以及為何解釋邏輯是基礎。",
     "1. 既有理論：連結到成熟理論或概念架構的核心邏輯\n2. 相似情境的實證：說明類似關係曾經出現，但仍須搭配合理的邏輯解釋\n3. 解釋邏輯／中介狀態或過程：描述 X 如何透過中間狀態影響 Y；若提出中介要考慮如何檢驗\n4. 三者互補，但不能用引用或相關性取代因果推論\n5. 缺少解釋邏輯，引用理論難以令人信服，只有實證會讓讀者問「為什麼」（Sparrowe & Mayer, 2011）"),
    ("論文寫作", "medium", "審稿人評估假設建構時常指出哪三種問題？請說明並提出避免方式。",
     "1. 缺乏特異性：理論過於一般，無法解釋具體變項關係（例：社會交換理論）\n2. 碎片化的理論：每條假設由不同理論支撐，沒有整合成一致敘事，像事後找理論配合變項\n3. 陳述顯而易見的事實：假設被支持得太充分，結論缺乏趣味；可思考反向關係或虛無假設是否也合理\n4. 核心：合理不等於有趣，更不等於理論貢獻"),
    ("論文寫作", "medium", "研究使用多個理論時，有哪三種方式？各自的要求與風險為何？",
     "1. 競爭理論：提出競爭性預測再以資料檢驗；風險是讀者不清楚為何其中一種應勝出\n2. 理論結合：解釋同一現象的不同面向；風險是只因變項各自重要就放進同一模型\n3. 整合理論：說明理論如何互補、彼此需要；要求深入理解各理論核心邏輯\n4. 每增加一個理論都要回答：為什麼研究問題需要它、帶來什麼獨特貢獻\n5. 盡量以一個理論為主"),
    ("論文寫作", "easy", "何謂理論一致性？研究者應如何回答「為什麼是這些變項，而且只有這些」？",
     "1. 模型不能只是變項的集合，必須由清楚的研究問題統整\n2. 說明為什麼選擇這些解釋變項\n3. 說明變項如何彼此連結、假設之間彼此呼應\n4. 說明為什麼沒有納入其他看似相關的變項\n5. 重要的是變項之間的理論連結，而不是架構圖本身"),
    # ---- 研究方法類題（依課程範圍改寫，非原題）
    ("抽樣與誤差", "easy", "請說明機率抽樣與非機率抽樣的差異，各列出常見的方法並舉例，並說明研究者在什麼情況下會選擇非機率抽樣。",
     "1. 機率抽樣：每個單位被抽中的機率已知且不為零，可推論母體\n2. 機率抽樣方法：簡單隨機、系統、分層、集群、多階段，各舉一例\n3. 非機率抽樣：抽中機率未知，推論受限\n4. 非機率抽樣方法：便利、立意（判斷）、滾雪球（及配額），各舉一例\n5. 選擇時機：母體清冊難取得、探索性研究、隱藏族群、成本考量\n6. 結論：抽樣方式要配合研究目的與推論需求"),
    ("抽樣與誤差", "medium", "研究結果可能受到系統變異、抽樣誤差與未回應誤差影響。請分別定義並說明如何降低，再說明社會期許偏誤與共同方法偏誤屬於哪一類問題。",
     "1. 系統變異：由自變數或外生變數造成的組間差異，需區分欲研究與干擾來源\n2. 抽樣誤差：樣本統計量與母體參數的差距，增加樣本數、機率抽樣可降低\n3. 未回應誤差：未回應者與回應者系統性不同，追蹤催收、比較早晚回應者\n4. 社會期許偏誤：受訪者依社會期待作答，屬測量偏誤\n5. 共同方法偏誤：來自同一方法或來源的變異\n6. 降低方式與結論"),
    ("抽樣與誤差", "hard", "假設你以網路問卷、滾雪球方式蒐集台灣上班族資料，且自變數與依變數皆由同一人同一時間填答。請指出這個設計可能產生的誤差與偏誤，並提出改善方案。",
     "1. 非機率抽樣造成的樣本代表性問題\n2. 自我選擇與未回應誤差\n3. 共同方法偏誤與社會期許偏誤\n4. 橫斷面無法推論因果\n5. 改善：多來源、分時點、檢查早晚回應者差異、程序控制\n6. 結論：誠實寫入限制"),
    ("混合方法", "hard", "依三角檢證的混合方法研究架構，研究者應如何依理論目的與方法目的選擇研究設計？請說明兩種目的的內涵，以及它們如何回應理論貢獻。",
     "1. 理論目的：理論發展或理論檢驗\n2. 方法目的：類推性、控制與測量的精確度、情境的真實性，三者難以同時兼顧\n3. 以多種方法互補彼此的弱點（三角檢證）\n4. 設計類型：聚合式、序列式（解釋性、探索性）等，說明差異\n5. 如何對應理論意涵\n6. 結論：依目的選方法，而不是為了混合而混合"),
    ("混合方法", "medium", "請畫出（或用文字描述）一個聚合式（convergent）混合方法設計的流程，並說明質性與量化資料在哪個階段整合、如何處理兩者結果不一致。",
     "1. 質性與量化資料平行蒐集\n2. 各自分析\n3. 整合點：比較、合併或轉換資料\n4. 結果一致時的意涵\n5. 結果不一致時：重新檢視、補充資料、提出新解釋\n6. 結論"),
    ("量表", "medium", "研究者把國外量表翻譯成中文並刪掉兩題後使用，審稿人要求說明。請依量表改編的建議說明研究者應該怎麼做，並提供哪些效度證據。",
     "1. 翻譯：回譯程序\n2. 翻譯後的測量恆等性（至少度量與純量恆等）\n3. 縮短量表：兼顧理論與實證選題、透明報告刪題理由\n4. 事後刪題原則上避免\n5. 效度證據：CFA、與原版比較、收斂與區辨效度\n6. 結論：改編要透明並附證據"),
    ("控制變數", "medium", "請說明選擇與報告控制變數時應注意的事項（至少列出六項），並說明「定義清楚、衡量清楚」為什麼重要。",
     "1. 說明每個控制變數納入的理由\n2. 避免與依變數無關的無效控制變數\n3. 避免什麼都放的做法\n4. 清楚說明如何衡量\n5. 報告敘述統計與相關\n6. 比較有無控制變數的結果\n7. 定義與衡量清楚才能讓讀者判斷與複製\n8. 結論"),
    ("共同方法變異", "medium", "請列舉至少四種降低共同方法變異的程序性方法，說明各自的原理，並舉例如何應用在你的研究中。",
     "1. 不同來源（如主管評、客觀資料）\n2. 時間分離（分時點）\n3. 心理分離（掩飾題目關聯）\n4. 方法分離（不同量尺或格式）\n5. 匿名與降低評價顧慮、改善題項、題序安排\n6. 應用在自己的研究\n7. 結論：程序控制優先於事後統計"),
    ("中介與調節", "hard", "請定義中介與調節，畫出兩者的研究架構並說明分析方法，再說明檢驗調節效果時可能遇到的問題（例如信度、效果衰減）與處理方式。",
     "1. 中介定義：X 透過 M 影響 Y，回答「為何」\n2. 調節定義：Z 改變 X 與 Y 關係的強弱或方向，回答「何時」\n3. 架構圖描述\n4. 分析：中介用間接效果（bootstrap），調節用交互作用項、簡單斜率\n5. 問題：交互作用項信度降低使效果衰減、多重共線性、樣本數與檢定力\n6. 處理：中心化、提高測量信度、潛在變數交互作用\n7. 結論"),
    ("研究設計", "medium", "哪些研究以橫斷面資料投稿，容易被高品質期刊拒絕？哪些情況下橫斷面設計仍可被接受？",
     "1. 研究問題涉及因果或改變，卻用橫斷面資料\n2. 中介模型但 X、M、Y 同時測量\n3. 同一來源、同一時間造成共同方法變異\n4. 可接受的情況：描述性或相關性問題、理論關注個體間差異、搭配多來源或其他研究補強\n5. 補強方式\n6. 結論：方法要能回答研究問題"),
    ("控制變數", "easy", "一個變數要符合哪三個條件才適合作為控制變數？請說明並各舉一例，再說明不符合時放進模型會有什麼後果。",
     "1. 與依變數有理論關聯\n2. 與自變數有關聯\n3. 不是核心機制（中介）的一部分\n4. 各舉一例\n5. 後果：降低檢定力、控制掉部分機制而低估效果、係數意義改變\n6. 結論"),
    ("論文寫作", "hard", "撰寫論文的理論貢獻時，作者最常犯哪些錯誤？請說明並提出如何寫出可信的貢獻。",
     "1. 只說填補缺口，沒說改變了什麼理解\n2. 宣稱的貢獻超過研究能支持的範圍\n3. 貢獻過於微小或顯而易見\n4. 沒有和既有理論對話\n5. 理論與實務意涵混淆\n6. 寫法：說明改變、挑戰或延伸了哪個理論觀點，並以結果支持\n7. 結論"),
    ("論文寫作", "medium", "依 Zhang 與 Shaw (2012) 提出的 3C（完整性、清晰性、可信度），研究結果（Results）章節應揭露哪些資訊？",
     "1. 完整性：敘述統計、相關矩陣、信度、所有假設的檢定結果\n2. 清晰性：依假設順序報告、表格清楚、說明統計方法\n3. 可信度：報告效果量與信賴區間、穩健性或替代分析、不支持的結果也要說明\n4. 與方法章節呼應\n5. 結論"),
    ("論文寫作", "medium", "提出研究架構時，如何讓理論具備一致性（coherence）？依此原則準備研究文稿時，作者會做哪些事？",
     "1. 由整體研究問題驅動\n2. 說明為什麼選這些變項、它們如何連結、為什麼沒納入其他變項\n3. 假設之間彼此呼應\n4. 準備文稿：先寫研究問題、畫架構、每條假設說明理論邏輯、刪除無關變項\n5. 結論：重要的是理論連結而不是圖本身"),
    ("研究選題", "medium", "依 Colquitt 與 George (2011) 對研究選題的觀點，一個好的研究主題可從哪五個面向評估？請逐一說明，並以你的研究題目檢視。",
     "1. 重要性（significance）：是否回應重大挑戰或重要問題\n2. 新穎性（novelty）：是否改變或挑戰既有理解\n3. 好奇心（curiosity）：是否引起讀者興趣\n4. 範圍（scope）：研究範圍是否足以產生貢獻，避免過窄或顯而易見\n5. 可行動性（actionability）：結果能否轉化為實務建議\n6. 以自己的題目逐一檢視\n7. 結論：選題決定了後續貢獻的上限"),
    ("研究選題", "hard", "研究主題的範圍（scope）若過窄，常導致假設陳述顯而易見的事實。請說明兩者的關係，並提出擴大範圍或提高理論趣味性的做法。",
     "1. 範圍過窄的表現：只檢驗已知關係、單一情境\n2. 與「陳述顯而易見的事實」的關係：結果可預期、缺乏趣味\n3. 做法：加入邊界條件或機制、考慮反向關係或虛無假設、跨層次或跨情境\n4. 避免過度擴張而失焦\n5. 結論：合理不等於有趣"),
    # ---- 質性與量化
    ("質性與量化", "medium", "請比較質性研究與量化研究：從研究目的、研究問題、抽樣、資料、分析方式、品質判準與推論方式至少五個面向說明差異。",
     "1. 目的：理解意義與過程 vs 檢驗假設與關係\n2. 研究問題：如何、為何 vs 多少、是否\n3. 抽樣：理論或立意抽樣 vs 機率抽樣、大樣本\n4. 資料：訪談、觀察、文件 vs 問卷、實驗、次級資料\n5. 分析：歸納編碼、主題分析 vs 統計檢定\n6. 品質判準：可信賴性 vs 信度與效度\n7. 推論：分析性類推 vs 統計推論\n8. 結論：依研究問題選擇，兩者可互補"),
    ("質性與量化", "hard", "質性研究與量化研究背後各有什麼哲學觀點（本體論、知識論）？請說明哪些理論或典範可以解釋兩者的差異，以及混合方法如何處理這個差異。",
     "1. 量化：實證主義、後實證主義，認為有可觀察測量的客觀實在\n2. 質性：詮釋主義、建構主義，認為意義由人建構、需在情境中理解\n3. 推理邏輯：演繹 vs 歸納（及溯因）\n4. 典範觀點（如 Guba & Lincoln 的研究典範）說明兩者差異\n5. 混合方法：實用主義，以研究問題為核心整合兩者\n6. 結論"),
    ("質性與量化", "medium", "請以方法契合（methodological fit）的觀點，說明理論發展成熟度如何影響研究者選擇質性、量化或混合方法。",
     "1. 方法契合：研究問題、既有文獻、研究設計與貢獻的一致性（Edmondson & McManus, 2007）\n2. 新生理論：開放問題、質性資料、歸納\n3. 中間理論：新構念關係、混合方法\n4. 成熟理論：聚焦假設、量化資料、統計檢定\n5. 不契合的後果\n6. 結論"),
    ("質性與量化", "medium", "量化研究以信度與效度判斷品質，質性研究則強調可信賴性。請說明可信賴性的四個判準，並與量化的對應概念比較。",
     "1. 可信性（credibility）↔ 內部效度：長期投入、三角檢證、成員檢核\n2. 可遷移性（transferability）↔ 外部效度：厚實描述\n3. 可靠性（dependability）↔ 信度：過程可稽核\n4. 可確認性（confirmability）↔ 客觀性：稽核軌跡、反思\n5. 結論（Lincoln & Guba；Nowell et al., 2017）"),
    ("質性與量化", "hard", "同樣研究「期末分組報告中的搭便車行為」，請分別設計一個質性研究與一個量化研究，說明研究問題、資料蒐集、分析方法與可得到的不同貢獻，並說明哪一個理論可以同時支撐兩種設計。",
     "1. 質性設計：研究問題（搭便車如何形成、成員如何詮釋）、訪談或觀察、主題分析或 Gioia\n2. 量化設計：研究問題（哪些因素影響搭便車程度）、問卷、迴歸或 SEM\n3. 兩者貢獻的差異：過程與意義 vs 關係與類推\n4. 共同理論：如社會交換理論或社會惰化觀點\n5. 混合的可能\n6. 結論"),
    ("論文寫作", "easy", "研究題目為什麼需要「原因」與「故事」？請說明如何說服讀者這個題目值得做。",
     "1. 題目不等於變數的排列\n2. 原因：現象或文獻中的張力\n3. 故事：誰會受益、能解決什麼\n4. 檢查新穎性與重疊度\n5. 以 5C 串起來"),
]

OUTLINE_TEMPLATE = ("1. 破題：重述題意並定義關鍵名詞（{terms}）\n2. 理論或文獻依據：誰提出、核心主張\n3. 分點論述：比較、條件或步驟，每點附一句理由\n"
                    "4. 舉例：用自己的研究題目或一篇文獻說明\n5. 評論與限制\n6. 結論：一句話回答題目")
OUTLINE_TEMPLATE_EN = ("1. Opening: restate the question and define key terms ({terms})\n2. Theory or literature: who proposed it and the core claim\n"
                       "3. Main points: compare, conditions or steps, one reason each\n4. Example: your own topic or one paper\n5. Critique and limits\n6. Conclusion: answer in one sentence")


def seed_ops(existing: list[dict]) -> list[dict]:
    have = {q["text"].strip() for q in existing}
    return [{"op": "create", "entity": "question", "data": {"folder": folder, "kind": "predicted", "difficulty": level, "text": text,
                                                            "outline": outline, "source": "HELPHD 範例題庫", "minutes": 30,
                                                            "qtype": qtype_of(text), "rubric": rubric_text(qtype_of(text))}}
            for folder, level, text, outline in SEED if text not in have]


def key_terms(text: str, limit: int = 8) -> list[str]:
    return [w for w in topic_mod.tokens(text) if len(w) > 1][:limit]


def outline_for(question: str, lang: str = "zh") -> dict:
    terms = "、".join(key_terms(question, 5)) or "…"
    template = OUTLINE_TEMPLATE_EN if lang == "en" else OUTLINE_TEMPLATE
    verbs = [v for v in ("比較", "說明", "評論", "舉例", "定義", "分析", "設計", "compare", "explain", "evaluate", "define", "design") if v in question.lower()]
    asks = len(re.findall(r"[？?]|並|以及|；", question)) + 1
    analysis = (f"Key terms: {terms}\nTask verbs: {', '.join(verbs) or 'explain'}\nParts to answer: about {asks}" if lang == "en"
                else f"關鍵詞：{terms}\n題目要求的動作：{'、'.join(verbs) or '說明'}\n需要回答的子題：約 {asks} 個，逐一對應、不要漏答")
    return {"analysis": analysis, "outline": template.format(terms=terms), "method": "rules"}


def predict_rules(snapshot: dict, folder: str = "", lang: str = "zh") -> list[dict]:
    """Candidate questions from what the workspace already holds: frequent past topics, 5C reading notes, variables."""
    out: list[dict] = []
    past = [q for q in snapshot.get("questions", []) if q["kind"] == "past" and (not folder or q["folder"] == folder)]
    counts = Counter(w for q in past for w in set(key_terms(q["text"], 12)))
    asked = {q["text"].strip() for q in snapshot.get("questions", [])}
    for term, n in counts.most_common(6):
        if n < 2:
            break
        out.append({"text": f"「{term}」在歷屆考題出現 {n} 次。請完整說明{term}的定義、理論基礎與研究上的應用，並評論其限制。" if lang != "en"
                    else f"“{term}” appeared in {n} past questions. Define it, explain its theoretical basis and research use, and discuss its limits.",
                    "folder": folder or "考題預測", "reason": f"past ×{n}", "difficulty": "medium"})
    for p in snapshot.get("papers", []):
        if folder and (p.get("folder") or "") != folder:
            continue
        if not (p.get("c_complication") or p.get("c_contribution")):
            continue
        who = (p.get("authors") or "").split(";")[0].split(",")[0].strip() or p["title"][:30]
        ref = f"{who} ({p.get('year') or 'n.d.'})"
        out.append({"text": f"請說明 {ref} 一文想解決的缺口、採取的研究方法與主要貢獻，並評論其研究設計的限制。" if lang != "en"
                    else f"Explain the gap, method and main contribution of {ref}, and critique its research design.",
                    "folder": folder or p.get("folder") or "文獻解析", "reason": "5C notes", "difficulty": "medium", "paper_id": p["id"]})
    core = [v for v in snapshot.get("variables", []) if v["role"] in ("iv", "dv", "med", "mod")]
    for v in core[:4]:
        nm = v.get("name_zh") or v.get("name_en") or v["symbol"]
        out.append({"text": f"請定義「{nm}」，說明常用的測量方式與效度證據，並討論以自評問卷測量時可能的偏誤。" if lang != "en"
                    else f"Define “{v.get('name_en') or nm}”, describe common measures and validity evidence, and discuss biases of self-report.",
                    "folder": folder or "我的研究", "reason": "my variables", "difficulty": "easy"})
    seen, unique = set(), []
    for q in out:
        if q["text"] not in asked and q["text"] not in seen:
            seen.add(q["text"])
            unique.append(q)
    return unique[:12]


def coverage(outline: str, answer: str) -> dict:
    """How many outline points the answer touches (keyword overlap per point). Rule-based feedback."""
    points = [re.sub(r"^\s*\d+[.、)]\s*", "", line).strip() for line in (outline or "").splitlines() if line.strip()]
    answer_tokens = set(topic_mod.tokens(answer))
    answer_text = answer or ""
    hit, missed = [], []
    for point in points:
        words = [w for w in topic_mod.tokens(point) if len(w) > 1]
        found = sum(1 for w in words if w in answer_tokens or w in answer_text)
        (hit if words and found / len(words) >= 0.34 else missed).append(point)
    length = len(re.findall(r"[㐀-鿿]", answer_text)) + len(re.findall(r"[A-Za-z]+", answer_text))
    pct = round(100 * len(hit) / len(points)) if points else 0
    structure = 10 if len(re.findall(r"\n\s*\S", answer_text)) >= 3 else 0
    score = max(0, min(100, round(pct * 0.75 + min(length, 800) / 800 * 15 + structure)))
    return {"score": score, "coverage": pct, "hit": hit, "missed": missed, "length": length, "method": "rules"}


def predict_prompt(snapshot: dict, folder: str, lang: str) -> tuple[str, str]:
    past = [q["text"][:300] for q in snapshot.get("questions", []) if q["kind"] == "past" and (not folder or q["folder"] == folder)][:25]
    notes = [f"{p['title'][:120]} — gap: {(p.get('c_complication') or '')[:200]} contribution: {(p.get('c_contribution') or '')[:200]}"
             for p in snapshot.get("papers", []) if (not folder or (p.get("folder") or "") == folder)][:20]
    language = "English" if lang == "en" else "Traditional Chinese (Taiwan)"
    system = ("You are an examiner for a graduate research-methods essay exam. From the past questions and reading notes, predict the essay "
              f"questions most likely to be asked next. Write in {language}. Reply with ONE JSON object: "
              '{"questions": [{"text": str, "reason": str, "difficulty": "easy"|"medium"|"hard", "outline": str}]} with 6 questions. '
              "Each outline is a numbered answer structure, one point per line.")
    return system, f"Folder/topic: {folder or '-'}\nPast questions:\n- " + "\n- ".join(past or ["(none)"]) + "\n\nReading notes:\n- " + "\n- ".join(notes or ["(none)"])


def analyze_prompt(question: dict, paper: dict | None, lang: str) -> tuple[str, str]:
    language = "English" if lang == "en" else "Traditional Chinese (Taiwan)"
    system = ("You coach a graduate student for an essay exam. Analyse the question: what it really asks, key terms, the theory or papers "
              f"to cite, common mistakes. Then give a numbered answer outline, one point per line. Write in {language}. "
              'Reply with ONE JSON object: {"analysis": str, "outline": str}.')
    user = "Question: " + question["text"][:2000]
    if paper:
        user += f"\nRelated paper: {paper['title']} — {(paper.get('c_complication') or '')[:300]} {(paper.get('c_contribution') or '')[:300]}"
    return system, user


def grade_prompt(question: dict, answer: str, lang: str) -> tuple[str, str]:
    language = "English" if lang == "en" else "Traditional Chinese (Taiwan)"
    system = ("You grade a graduate essay-exam answer strictly but constructively. Score 0-100 on: answering every part of the question, "
              "correct concepts and citations, structure, examples, and critique. "
              f"Write in {language}. Reply with ONE JSON object: "
              '{"score": int, "strengths": str, "gaps": str, "rewrite_tip": str}.')
    return system, f"Question: {question['text'][:2000]}\nExpected outline:\n{(question.get('outline') or '')[:2000]}\n\nAnswer:\n{answer[:8000]}"


# ---------------------------------------------------------------- questions from an uploaded paper
METHODS = [
    (r"問卷|survey|questionnaire", "問卷調查", "a survey"), (r"實驗|experiment|random(ly)? assign", "實驗設計", "an experiment"),
    (r"訪談|interview", "訪談", "interviews"), (r"個案研究|case study", "個案研究", "a case study"),
    (r"縱貫|longitudinal|panel data|time[- ]lagged", "縱貫／分時點資料", "longitudinal data"), (r"次級資料|archival|secondary data", "次級／檔案資料", "archival data"),
    (r"主題分析|thematic analysis", "主題分析", "thematic analysis"), (r"紮根|grounded theory|gioia", "紮根理論／Gioia 方法", "grounded theory"),
    (r"結構方程|SEM\b|structural equation", "結構方程模式", "structural equation modelling"), (r"迴歸|regression", "迴歸分析", "regression"),
    (r"後設分析|meta-analysis", "後設分析", "a meta-analysis"), (r"混合方法|mixed[- ]method", "混合方法", "mixed methods"),
]


def paper_facts(text: str, filename: str = "") -> dict:
    """What a rule-based reader can tell about a paper: title, methods, hypotheses, frequent terms."""
    from . import integrations as integ
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    stem = re.sub(r"\.[A-Za-z0-9]+$", "", filename)

    def titleish(ln: str) -> bool:
        if re.match(r"^(abstract|摘要|keywords|doi|https?:|vol\.|©|copyright|journal|article|original|research[- ]article)", ln, re.I) or re.search(r"\d{4}|@|www\.", ln):
            return False
        return (len(ln.split()) >= 4 and len(ln) <= 200) or (topic_mod.has_cjk(ln) and 8 <= len(ln) <= 80)

    head = lines[:25]
    org = re.compile(r"(?:大學|學系|研究所|學院|學位學程|系所|University|Department|College|School|Institute)\s*$", re.I)
    marker = next((i for i, ln in enumerate(head[:12]) if re.fullmatch(r"(?:碩士|博士)(?:學位)?論文|(?:博士|碩士)?論文計畫書|研究計畫書|(?:master'?s?|doctoral|ph\.?d\.?)\s+(?:thesis|dissertation)", ln, re.I)), None)
    first = None
    if marker is not None:  # a thesis cover: the title is what follows 「碩士論文」, often on two or three lines
        block = []
        for ln in head[marker + 1: marker + 5]:
            if org.search(ln) or re.search(r"教授|研究生|advisor|student", ln, re.I) or (block and topic_mod.has_cjk(block[0]) != topic_mod.has_cjk(ln)):
                break
            block.append(ln)
        if block and len("".join(block)) >= 8:
            joined = ("" if topic_mod.has_cjk(block[0]) else " ").join(block)
            return _facts(joined, text, filename, lines)
    first = next((i for i, ln in enumerate(head) if titleish(ln) and not org.search(ln)), None)
    title = stem
    if first is not None:
        title = head[first]
        nxt = head[first + 1] if first + 1 < len(head) else ""
        label = re.search(r"^(?:作者|報告者?|授課|指導|學生|日期|author|advisor|student|date|by)\s*[:：]|教授|研究生|作者|advisor|author|student|university|大學|學系|研究所", nxt, re.I)
        dangling = re.search(r"\b(?:on|of|in|for|and|to|with|between|among|from|the|a|an|across|under|through)$|[:：-]$", title, re.I)
        if nxt and (titleish(nxt) or (dangling and len(nxt) <= 80 and not re.search(r"\d|@", nxt))) and not label and not head[first].endswith((".", "。")) and len(title) < 90:
            title += ("：" if topic_mod.has_cjk(title) and topic_mod.has_cjk(nxt) else " ") + head[first + 1]  # a wrapped title, or title and subtitle
            last = head[first + 2] if first + 2 < len(head) else ""
            still_dangling = re.search(r"\b(?:on|of|in|for|and|to|with|between|among|from|the|a|an)$|[:：-]$", title, re.I)
            if last and (still_dangling or len(last.split()) == 1) and len(last.split()) <= 3 and re.fullmatch(r"[A-Z][A-Za-z\- ]+", last) and not org.search(last):
                title += " " + last
    return _facts(title, text, filename, lines)


def _facts(title: str, text: str, filename: str, lines: list[str]) -> dict:
    from . import integrations as integ
    hits = sorted(((len(re.findall(pattern, text, re.I)), zh, en) for pattern, zh, en in METHODS), reverse=True)
    methods = [(zh, en) for n, zh, en in hits if n >= (3 if len(text) > 5000 else 1)][:2]
    try:
        fw = integ.extract_framework_rules(text[:120_000])
    except Exception:
        fw = {"variables": [], "relations": []}
    names = {v.get("key"): (v.get("name_zh") or v.get("name_en") or "") for v in fw.get("variables", [])}
    short = lambda n: bool(n) and (len(n) <= 16 if topic_mod.has_cjk(n) else len(n.split()) <= 5)  # noqa: E731
    hyps = []
    for r in fw.get("relations", []):
        a, b = names.get(r.get("source")), names.get(r.get("target"))
        if r.get("label") and short(a) and short(b):  # only labelled hypotheses (H1, 假設一): prose is too noisy
            hyps.append({"label": r["label"], "source": a, "target": b, "kind": r.get("kind") or "effect"})
    flat = re.sub(r"[‐\-]\n(?=[a-z])", "", text[:200_000]).replace("\n", " ")
    stated = []
    for m in re.finditer(r"\b(H\d{1,2}[a-z]?|Hypothesis\s+\d{1,2}[a-z]?|假設\s*[一二三四五六七八九十\d]+)\s*[.:：)）]\s*([A-Z\u4e00-\u9fff][^。]{20,400}?[.。])", flat):
        lab = re.sub(r"\s+", " ", m.group(1)).replace("Hypothesis ", "H")
        if lab not in {h["label"] for h in stated}:
            stated.append({"label": lab, "text": re.sub(r"\s+", " ", m.group(2)).strip()})
    sample = text[:80_000]
    pairs = Counter()
    for chunk in re.split(r"[.\n,;:()\[\]?!]", sample):  # pairs never cross a sentence or line break
        words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z\-]{2,}", chunk)]
        pairs.update(f"{a} {b}" for a, b in zip(words, words[1:]) if a not in topic_mod.EN_STOP and b not in topic_mod.EN_STOP and len(a) > 3 and len(b) > 3)
    singles = Counter(w for w in topic_mod.tokens(sample, unique=False) if (len(w) > 4 or topic_mod.has_cjk(w)) and len(w) > 1)
    generic = {"author", "journal", "table", "figure", "result", "paper", "article", "example", "research", "researcher", "study", "which", "their", "these",
               "content", "downloaded", "subject", "https", "academy", "management", "chapter", "stage", "press", "university", "would", "could", "should", "other", "about", "there", "where", "have", "been", "were", "also", "more", "than", "such", "they", "many"}
    terms = [p for p, n in pairs.most_common(12) if n >= 5 and not (set(p.split()) & generic)][:5]
    covered = set(" ".join(terms).split())
    terms += [w for w, n in singles.most_common(60) if n >= 5 and w not in generic and w not in GENERIC_ZH and not any(c.startswith(w[:5]) for c in covered)][: 8 - len(terms)]
    proper = _proper_nouns(text)
    terms = [t for t in terms if not (set(t.split()) & proper)]
    stated.sort(key=lambda h: [int(x) if x.isdigit() else x for x in re.findall(r"\d+|[a-z]", h["label"])])
    facts = {"title": title[:200], "methods": methods[:4], "hypotheses": hyps, "stated": stated[:8], "terms": terms, "chars": len(text)}
    facts.update(doc_signals(text, lines, proper))
    facts["kind"] = _doc_kind(text, lines, facts)
    return facts


ZH_NUM = {"兩": 2, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
EN_NUM = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
SECTION_WORDS = set("abstract introduction method methods results discussion conclusion conclusions references appendix background "
                    "research question research questions literature review limitations implications future research keywords".split(" ")) | {
    "research question", "research questions", "literature review", "future research"}
GENERIC_ZH = set("理論 資料 方法 問題 研究 蒐集 過程 分析 結果 目的 內容 概念 部分 方式 情況 影響 作者 文章 報告 本文 我們 他們 因此 以及 透過 進行".split())


def _proper_nouns(text: str) -> set[str]:
    """Lower-case forms of words that are almost always capitalised in the text (author names, places)."""
    caps, total = Counter(), Counter()
    for w in re.findall(r"(?<![.!?]\s)\b[A-Za-z][a-z]{2,}\b", text[:150_000]):
        total[w.lower()] += 1
        if w[0].isupper():
            caps[w.lower()] += 1
    return {w for w, n in total.items() if n >= 3 and caps[w] / n >= 0.85 and w not in topic_mod.EN_STOP}


def _short(ln: str, limit: int = 18) -> bool:
    return 1 < len(ln) <= limit and not re.search(r"[。，,.;；:：!?？]$", ln)


def doc_signals(text: str, lines: list[str], proper: set[str] | None = None) -> dict:
    """What the document itself offers to ask about: bilingual terms, comparisons, lists of N things,
    pros and cons, and step-by-step processes (typical of lecture notes and seminar slides)."""
    proper = proper or set()
    terms: list[tuple[str, str]] = []
    seen = set()
    for zh, en in re.findall(r"([\u4e00-\u9fff]{2,12})\s*[（(]\s*([A-Z][A-Za-z\-]+(?:[ \-][A-Za-z\-]+){0,4})\s*[)）]", text):
        if len(zh) > 6:  # 「文章引入了一個權變框架」→「權變框架」
            zh = re.split(r"了|是|為|一個|一種|的|將|以|在", zh)[-1]
        key = en.lower()
        if key in SECTION_WORDS or key in seen or len(zh) < 2 or zh in GENERIC_ZH:
            continue
        seen.add(key); terms.append((zh, en))
    terms = [(a, b) for a, b in terms if not any(a and a != c and a in c for c, _ in terms)]  # 「適配」 inside 「方法論適配」
    for en in re.findall(r"(?m)^[（(]\s*([A-Z][A-Za-z\-]+(?: [A-Za-z\-]+){0,4})\s*[)）]$", text):
        if en.lower() not in seen:
            seen.add(en.lower()); terms.append(("", en))

    comparisons = []
    for i, ln in enumerate(lines):
        m = (re.search(r"([\u4e00-\u9fffA-Za-z]{2,12})(?:與|和|及|vs\.?|VS)([\u4e00-\u9fffA-Za-z]{2,12}?)(?:之|的)?(?:對比|比較|差異|異同)", ln)
             or re.search(r"\b([A-Za-z][a-z]+(?: [a-z]+)?)\s+(?:vs\.?|versus)\s+([a-z]+(?: [a-z]+)?)", ln, re.I))
        if not m or len(ln) > 60 or any(re.match(r"^(?:及|以|並|其|而|與|和|的|在|將|對)", g) for g in (m.group(1), m.group(2))):
            continue
        window = [x for x in lines[i + 1: i + 24] if _short(x, 14)]
        dims = [x for x, n in Counter(window).items() if n >= 2][:6]
        comparisons.append({"a": m.group(1), "b": m.group(2), "dims": dims})

    lists = []
    for m in re.finditer(r"([三四五六七八九兩二]|[2-9])\s*(?:種|個|項|大|類|階段|步驟)([\u4e00-\u9fff]{2,10})", text[:200_000]):
        n = ZH_NUM.get(m.group(1)) or int(m.group(1))
        what = re.sub(r"(?:之間)?(?:之|的)?(?:比較|異同|差異)$", "", m.group(2))
        if len(what) >= 2:
            lists.append({"n": n, "what": what, "zh": True})
    for m in re.finditer(r"\b(two|three|four|five|six|seven|eight)\s+((?:[a-z\-]+ ){0,2}(?:approaches|types|recommendations|steps|stages|dimensions|criteria|strategies|elements|categories|forms|issues|practices|conditions|principles|questions))\b", text[:200_000], re.I):
        before = text[max(0, m.start() - 200): m.start()]
        if re.search(r"\b(?:these|those|latter|former|both|other|the)\s+$", before, re.I):
            continue  # "these latter two criteria" points back; it does not announce a list
        clause = re.split(r"(?<=[.;:!?])\s+", before)[-1].replace("\n", " ")
        quote = re.sub(r"\s+", " ", (clause + text[m.start(): m.end()]))[-140:].strip()
        lists.append({"n": EN_NUM[m.group(1).lower()], "what": m.group(2).lower(), "zh": False, "quote": quote})
    uniq, keys = [], set()
    for x in lists:
        k = (x["n"], x["what"][:6])
        if k not in keys:
            keys.add(k); uniq.append(x)
    # scholars the text cites ("Gioia (2013)", "Eisenhardt & Graebner, 2007", "Langley et al. 1999")
    cited = Counter(m.lower() for m in re.findall(r"\b([A-Z][a-z]{3,})(?:\s*(?:&|and)\s*[A-Z][a-z]+)?(?:\s+et\s+al\.?)?,?\s*[(（]?(?:19|20)\d{2}", text[:150_000]))
    cited.update(m.lower() for m in re.findall(r"\b([A-Z][a-z]{3,})\s*(?:方法|的方法|學派|取向|approach|method)", text[:150_000]))
    names = [w for w, n in cited.most_common(8) if n >= 2 and w not in SECTION_WORDS and w not in {"journal", "management", "academy", "review", "table", "figure"}]

    proscons = []
    for m in re.finditer(r"([\u4e00-\u9fffA-Za-z]{2,10}?)的?(?:優點與(?:局限性?|限制|缺點)|優缺點|優勢與(?:限制|局限))", text):
        proscons.append(m.group(1))
    for m in re.finditer(r"\b(?:advantages|strengths|benefits) and (?:limitations|disadvantages|weaknesses|drawbacks) of ([a-z][a-z \-]{2,40}?)(?:[.,;:)]|\s(?:is|are|in|for)\b)", text, re.I):
        proscons.append(m.group(1).strip())

    processes = []
    for i, ln in enumerate(lines):
        m = re.fullmatch(r"([^，,。：:；;]{2,12}?)(?:與|和)?(?:研究)?(?:流程|步驟|程序)", ln)
        if not m:
            continue
        steps = []
        for x in lines[i + 1: i + 10]:
            if not _short(x, 16) or re.match(r"[\d０-９]", x) or re.search(r"[，,：:]", x) or len(x) < 3:
                break
            steps.append(x)
        if len(steps) >= 3:
            processes.append({"what": m.group(1), "steps": steps[:8]})

    slides = bool(re.search(r"報告者|授課(?:老師|教授)|簡報大綱|^大綱$|slides?\b", "\n".join(lines[:40]), re.I | re.M))
    return {"bilingual": terms[:10], "comparisons": comparisons[:3], "lists": uniq[:4], "names": names, "proscons": list(dict.fromkeys(proscons))[:3],
            "processes": processes[:2], "slides": slides}


def _doc_kind(text: str, lines: list[str], f: dict) -> str:
    head = (f.get("title") or "") + " " + text[:4000]
    short_lines = sum(1 for ln in lines if len(ln) <= 20)
    if f.get("slides") or (lines and short_lines / len(lines) > 0.55 and len(text) < 40_000):
        return "notes"
    if re.search(r"\breview\b|best[- ]practice|meta-analy|文獻回顧|系統性回顧|後設分析", head, re.I):
        return "review"
    if f.get("hypotheses") or f.get("stated") or re.search(r"\bhypothes[ie]s\b|假設\s*[一二三四1-9]", text[:60_000], re.I):
        return "empirical"
    if re.search(r"\bframework\b|\bwe propose\b|\bconceptual\b|框架|模型", head, re.I):
        return "conceptual"
    return "empirical" if f.get("methods") else "conceptual"


def from_paper_rules(text: str, filename: str = "", folder: str = "", lang: str = "zh") -> dict:
    """Questions built from what this document actually contains. Content-specific questions come first
    (its comparisons, lists, terms, processes); the general ones are chosen by the kind of document."""
    f = paper_facts(text, filename)
    zh = lang != "en"
    kind = f["kind"]
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()][:40]
    on_cover = any(f["title"][:10] in ln for ln in lines[:2])  # slide decks: a title not on the cover is just some slide's heading
    if kind == "notes" and (not on_cover or re.search(r"\d{4}[./-]\d{1,2}|報告|[、，,]|^[\u4e00-\u9fff]{2,6}$", f["title"]) or len(f["title"]) > 40):
        stem = re.sub(r"^[0-9a-f]{8}-|\.[A-Za-z0-9]+$", "", filename).replace("_", " ").strip()
        f["title"] = re.sub(r"^\d{3,4}\s*", "", stem) or f["title"]
    name = f"「{f['title']}」" if zh else f"“{f['title']}”"
    it = {"notes": ("這份講義", "these notes"), "review": ("該文", "the paper"), "conceptual": ("該文", "the paper"), "empirical": ("該文", "the paper")}[kind]
    out = []

    def add(q_zh, q_en, o_zh, o_en, level="medium", reason="", qtype=""):
        text_ = q_zh if zh else q_en
        if any(q["text"] == text_ for q in out):
            return
        out.append({"text": text_, "outline": o_zh if zh else o_en, "difficulty": level, "reason": reason, "folder": folder,
                    "qtype": qtype or qtype_of(text_)})

    def label(zh_name: str, en_name: str) -> str:
        if zh:
            return f"{zh_name}（{en_name}）" if zh_name and en_name else (zh_name or en_name)
        return en_name or zh_name

    # ---- content-specific
    for c in f["comparisons"]:
        dims = c["dims"] or (["目的", "資料與樣本", "分析方式", "適用情境"] if zh else ["aims", "data and sample", "analysis", "when to use"])
        d_zh, d_en = "、".join(dims), ", ".join(dims)
        add(f"請比較{c['a']}與{c['b']}：至少從{d_zh}等面向說明差異，並各舉一個適合使用的研究情境。",
            f"Compare {c['a']} and {c['b']} on {d_en}, and give a research situation suited to each.",
            "\n".join([f"{i + 1}. {d}：兩者各自的特徵" for i, d in enumerate(dims)] + [f"{len(dims) + 1}. 各自適用的研究問題與情境", f"{len(dims) + 2}. 結論：依研究問題選擇，兩者可互補"]),
            "\n".join([f"{i + 1}. {d}: how each differs" for i, d in enumerate(dims)] + [f"{len(dims) + 1}. Situations suited to each", f"{len(dims) + 2}. Conclusion"]),
            "medium", "comparison", "compare")
    for p in f["processes"]:
        steps = p["steps"]
        add(f"請依序說明{p['what']}的流程（{'→'.join(steps[:6])}），並指出每一步最容易出錯的地方。",
            f"Walk through the {p['what']} process ({' → '.join(steps[:6])}) and name the most common mistake at each step.",
            "\n".join(f"{i + 1}. {st}：做什麼、注意什麼" for i, st in enumerate(steps)) + f"\n{len(steps) + 1}. 整體流程如何確保資料品質",
            "\n".join(f"{i + 1}. {st}: what and watch-outs" for i, st in enumerate(steps)) + f"\n{len(steps) + 1}. How the process protects data quality",
            "medium", "process", "explain")
    for x in f["proscons"][:1]:
        add(f"請說明{x}的優點與限制，並提出在研究中降低這些限制的做法。", f"Explain the advantages and limitations of {x}, and how a study can reduce the limitations.",
            f"1. {x}的定義與適用情境\n2. 優點（至少三項）\n3. 限制（至少三項）\n4. 降低限制的做法（設計、程序、搭配其他方法）\n5. 結論",
            f"1. What {x} is and when it fits\n2. Advantages (three or more)\n3. Limitations (three or more)\n4. Reducing the limitations\n5. Conclusion",
            "easy", "pros and cons", "explain")
    approachy = re.compile(r"方法|理論|建構|學派|取向|類型|策略|觀點|approach|method|theor|type|strateg|recommend|criteri|categor", re.I)
    lists = sorted([x for x in f["lists"] if approachy.search(x["what"])], key=lambda x: -x["n"])[:2]
    used_names = set()
    for L_ in lists:
        names = f["names"][:L_["n"]] if len(f["names"]) >= L_["n"] and re.search(r"方法|理論|建構|學派|取向|approach|method|theor", L_["what"], re.I) else []
        if names and tuple(names) in used_names:
            continue  # the same three scholars again: one question is enough
        used_names.add(tuple(names))
        what_q = L_["what"] if L_["zh"] or not zh else f"「{L_['what']}」"
        if not re.search(r"方法|理論|建構|學派|取向|類型|策略|觀點|approach|method|theor|type|strateg", L_["what"], re.I):
            # categories, criteria, recommendations: ask what they are, not how they compare as methods
            quote = L_.get("quote")
            lead_zh = f"{it[0]}寫道：“{quote}”。請說明這 {L_['n']} 項分別是什麼" if quote else f"{it[0]}提出{L_['n']}種{what_q}。請說明分別是什麼"
            lead_en = f"{it[1].capitalize()} writes: “{quote}”. Explain what the {L_['n']} are" if quote else f"{it[1].capitalize()} sets out {L_['n']} {L_['what']}. Explain what each is"
            add(f"{lead_zh}、各自的判斷依據或內涵，並舉一個研究上的例子。", f"{lead_en}, the basis of each, and give a research example.",
                "\n".join(f"{i + 1}. 第{i + 1}項：內容與判斷依據" for i in range(L_["n"])) + f"\n{L_['n'] + 1}. 研究上的例子\n{L_['n'] + 2}. 小結",
                "\n".join(f"{i + 1}. Item {i + 1}: what and why" for i in range(L_["n"])) + f"\n{L_['n'] + 1}. Research example\n{L_['n'] + 2}. Summary",
                "medium", f"{L_['n']} {L_['what']}", "explain")
            continue
        eg_zh = f"（例如 {'、'.join(n.title() for n in names)}）" if names else ""
        eg_en = f" (e.g. {', '.join(n.title() for n in names)})" if names else ""
        what_zh = what_q
        add(f"{it[0]}提到{L_['n']}{'種' if L_['zh'] else ' 項 '}{what_zh}{eg_zh}。請逐一說明其核心主張與做法，並比較它們最關鍵的差異與各自適用的研究問題。",
            f"{it[1].capitalize()} discusses {L_['n']} {L_['what']}{eg_en}. Explain each, then compare their key differences and the research questions each suits.",
            "\n".join(f"{i + 1}. 第{i + 1}項{('：' + names[i].title()) if i < len(names) else ''}的核心主張與做法" for i in range(L_["n"])) + f"\n{L_['n'] + 1}. 關鍵差異（比較表）\n{L_['n'] + 2}. 各自適用的研究問題\n{L_['n'] + 3}. 結論",
            "\n".join(f"{i + 1}. Item {i + 1}{(': ' + names[i].title()) if i < len(names) else ''}: core idea and practice" for i in range(L_["n"])) + f"\n{L_['n'] + 1}. Key differences\n{L_['n'] + 2}. Fitting research questions\n{L_['n'] + 3}. Conclusion",
            "hard" if L_["n"] >= 3 else "medium", f"{L_['n']} {L_['what']}", "compare" if L_["n"] >= 2 else "explain")
    if f["bilingual"]:
        picks = f["bilingual"][:3]
        names_ = "、".join(label(a, b) for a, b in picks) if zh else ", ".join(label(a, b) for a, b in picks)
        add(f"請定義{names_}，說明它們在{it[0]}論點中扮演的角色與彼此的關係，並各舉一個研究上的例子。",
            f"Define {names_}; explain the role each plays in the argument, how they relate, and give a research example of each.",
            "\n".join(f"{i + 1}. {label(a, b)}：定義與例子" for i, (a, b) in enumerate(picks)) + f"\n{len(picks) + 1}. 三者的關係\n{len(picks) + 2}. 在{it[0]}論點中的角色",
            "\n".join(f"{i + 1}. {label(a, b)}: definition and example" for i, (a, b) in enumerate(picks)) + f"\n{len(picks) + 1}. How they relate\n{len(picks) + 2}. Role in the argument",
            "easy", "key terms", "explain")
    for h in f["hypotheses"][:3]:
        verb = {"moderates": ("調節", "moderates"), "mediates": ("中介", "mediates")}.get(h["kind"], ("影響", "affects"))
        add(f"該文主張「{h['source']}」{verb[0]}「{h['target']}」{('（' + h['label'] + '）') if h['label'] else ''}。請說明其理論推導，並提出至少兩個替代解釋與可檢驗的方法。",
            f"The paper argues that {h['source']} {verb[1]} {h['target']}. Explain the theoretical reasoning and offer at least two alternative explanations and how to test them.",
            f"1. 定義 {h['source']} 與 {h['target']}\n2. 作者的理論機制\n3. 替代解釋一：反向因果或共同原因\n4. 替代解釋二：測量或樣本造成\n5. 如何以設計排除（分時點、實驗、控制變數）",
            "1. Define both constructs\n2. The authors' mechanism\n3. Alternative 1: reverse causality or a common cause\n4. Alternative 2: measurement or sample\n5. Designs that rule them out",
            "hard", h["label"] or "hypothesis", "apply")

    if not f["hypotheses"] and f.get("stated"):
        hs = f["stated"]
        first = hs[0]
        add(f"該文 {first['label']} 主張：“{first['text']}” 請說明這個假設的理論推導，並提出至少兩個替代解釋與可以排除它們的研究設計。",
            f"{first['label']} states: “{first['text']}” Explain the reasoning behind it, offer at least two alternative explanations and designs that rule them out.",
            "1. 假設中的自變數、依變數與預期方向\n2. 作者的理論機制\n3. 替代解釋一：反向因果或共同原因\n4. 替代解釋二：測量或樣本造成\n5. 如何以設計排除",
            "1. IV, DV and expected direction\n2. The authors' mechanism\n3. Alternative 1: reverse causality or common cause\n4. Alternative 2: measurement or sample\n5. Designs that rule them out",
            "hard", first["label"], "apply")
        if len(hs) >= 2:
            labels = "、".join(h["label"] for h in hs) if zh else ", ".join(h["label"] for h in hs)
            add(f"該文提出 {len(hs)} 個假設（{labels}）。請說明這些假設之間的邏輯關係：它們如何共同回答研究問題？哪一個最可能不被支持，為什麼？",
                f"The paper states {len(hs)} hypotheses ({labels}). How do they fit together to answer the research question? Which is least likely to be supported, and why?",
                "\n".join(f"{i + 1}. {h['label']}：在檢驗什麼" for i, h in enumerate(hs[:6])) + f"\n{min(len(hs), 6) + 1}. 假設之間的關係（平行、遞進、調節）\n{min(len(hs), 6) + 2}. 最可能不被支持的假設與理由",
                "\n".join(f"{i + 1}. {h['label']}: what it tests" for i, h in enumerate(hs[:6])) + f"\n{min(len(hs), 6) + 1}. How they relate\n{min(len(hs), 6) + 2}. The weakest one and why",
                "medium", "hypotheses", "explain")
    exp_list = next((x for x in f["lists"] if re.search(r"condition|scenario|group|treatment|情境|組別", x["what"], re.I)), None)
    if any("實驗" in m[0] for m in f["methods"]):
        steps = next((x for x in f["lists"] if re.search(r"step|stage|步驟|階段", x["what"], re.I)), None)
        extra_zh = (f"共 {exp_list['n']} 種實驗情境" if exp_list else "") + ("、" if exp_list and steps else "") + (f"分 {steps['n']} 個步驟進行" if steps else "")
        extra_en = (f"{exp_list['n']} conditions" if exp_list else "") + (", " if exp_list and steps else "") + (f"run in {steps['n']} steps" if steps else "")
        add(f"該文採用實驗設計{('（' + extra_zh + '）') if extra_zh else ''}。請說明自變數如何操弄、受試者如何分派、依變數如何測量，並評論其內部效度與外部效度。",
            f"The paper runs an experiment{(' (' + extra_en + ')') if extra_en else ''}. Explain how the IV was manipulated, how participants were assigned, how the DV was measured, and assess internal and external validity.",
            "1. 自變數與操弄方式（各情境的差異）\n2. 受試者與隨機分派\n3. 操弄檢核\n4. 依變數的測量\n5. 內部效度：混淆、需求特徵\n6. 外部效度：情境與樣本是否能推論到真實利害關係人",
            "1. IV and manipulation\n2. Participants and random assignment\n3. Manipulation check\n4. DV measures\n5. Internal validity\n6. External validity",
            "hard", "experiment", "critique")

    # ---- by kind of document
    if kind == "review":
        add(f"{name}回顧了哪些研究？請說明作者發現的常見做法與問題，以及提出的主要建議，並評論這些建議是否可行。",
            f"What did {name} review? Explain the common practices and problems the authors found, their main recommendations, and whether those are workable.",
            "1. 回顧範圍：期刊、年份、篇數與篩選方式\n2. 常見做法\n3. 主要問題與其後果\n4. 作者的建議（逐項）\n5. 建議的可行性與限制\n6. 對自己研究的提醒",
            "1. Scope of the review\n2. Common practices\n3. Main problems and consequences\n4. Recommendations\n5. Feasibility and limits\n6. Lessons for my study", "medium", "review", "explain")
        add(f"如果你的研究要遵循{name}的建議，你會具體怎麼做？請以你的研究設計逐步說明，並指出最難做到的一項。",
            f"If your study followed {name}'s recommendations, what would you do? Walk through your design and name the hardest one to meet.",
            "1. 我的研究設計概要\n2. 逐項對照建議：我會怎麼做\n3. 最難做到的建議與原因\n4. 替代或補救做法\n5. 結論", "1. My design\n2. Each recommendation applied\n3. The hardest one and why\n4. Workarounds\n5. Conclusion",
            "hard", "apply", "apply")
    elif kind == "notes" and re.search(r"文章作者|作者[:：]|Journal|Academy of|Review|\((?:19|20)\d{2}\)|(?:19|20)\d{2}\)", text[:1500]):
        add(f"請說明{name}的主要論點：它回應既有研究的什麼問題、提出什麼觀點或框架，以及對研究設計的啟示。",
            f"Explain the main argument of {name}: the problem in prior work it answers, the idea or framework it offers, and what it means for research design.",
            "1. 既有研究的問題\n2. 核心論點或框架\n3. 框架的要素與關係\n4. 對研究設計的啟示\n5. 可能的限制", "1. Problem in prior work\n2. Core argument or framework\n3. Elements and relations\n4. Implications for design\n5. Limits",
            "medium", "main argument", "explain")
    elif kind == "conceptual":
        add(f"請說明{name}提出的主要論點或框架：包含哪些要素、要素之間如何連結，以及它想解決既有文獻的什麼問題。",
            f"Explain the main argument or framework of {name}: its elements, how they connect, and the problem in prior work it addresses.",
            "1. 既有文獻的問題\n2. 框架的要素\n3. 要素之間的關係\n4. 框架的邊界條件\n5. 對研究設計的意涵", "1. Problem in prior work\n2. Elements\n3. Relations\n4. Boundary conditions\n5. Implications for design",
            "medium", "framework", "explain")
    elif kind == "empirical":
        add(f"請以 5C 架構說明{name}一文：既有共識、研究缺口、為何重要、作者如何解決，以及主要貢獻。", f"Using the 5C structure, explain {name}: common ground, gap, why it matters, course of action and contribution.",
            "1. Common ground：文獻已知什麼\n2. Complication：缺口、問題或謎題\n3. Concern：為什麼重要\n4. Course of action：研究設計與資料\n5. Contribution：理論與實務貢獻",
            "1. Common ground\n2. Complication: the gap\n3. Concern: why it matters\n4. Course of action: design and data\n5. Contribution", "easy", "5C", "explain")
        if f["methods"] and not any(q["reason"] == "experiment" for q in out):
            m_zh, m_en = "、".join(m[0] for m in f["methods"]), ", ".join(m[1] for m in f["methods"])
            add(f"該文採用{m_zh}。請評論這樣的研究設計能否回答其研究問題，並說明主要限制與改善方式。", f"The paper uses {m_en}. Evaluate whether this design can answer its research question; discuss limits and improvements.",
                "1. 研究問題的性質（描述、改變、因果）\n2. 設計與問題是否契合（方法契合）\n3. 因果推論三要件是否滿足\n4. 測量：共同方法變異、效度\n5. 樣本與外部效度\n6. 具體改善設計",
                "1. Nature of the question\n2. Methodological fit\n3. Conditions for causal inference\n4. Measurement: CMV, validity\n5. Sample and external validity\n6. Concrete improvements", "medium", m_zh if zh else m_en, "critique")
        add(f"假設你是{name}的審稿人，請提出三項最重要的批評與具體修改建議。", f"As a reviewer of {name}, give the three most important criticisms with concrete suggestions.",
            "1. 理論：貢獻是否清楚、論證是否充分\n2. 方法：設計、測量、分析\n3. 結果詮釋與限制\n每點：問題 → 為何重要 → 建議", "1. Theory\n2. Method\n3. Interpretation and limits\nFor each: issue → why it matters → suggestion", "hard", "review", "critique")
    if not f["bilingual"] and f["terms"] and len(out) < 5:
        terms = "、".join(f["terms"][:3]) if zh else ", ".join(f["terms"][:3])
        add(f"請定義{it[0]}的核心概念（{terms}），說明它們之間的關係，並比較與相近概念的差異。", f"Define the core concepts ({terms}), explain how they relate, and distinguish them from neighbouring concepts.",
            "1. 逐一定義\n2. 概念間的關係\n3. 與相近概念的區辨（jingle／jangle）\n4. 常用測量方式\n5. 小結", "1. Definitions\n2. Relations\n3. Distinction from similar concepts\n4. Common measures\n5. Summary", "easy", terms, "explain")
    add(f"請說明{it[0]}的內容如何應用到你自己的研究題目：可以借用什麼、需要修正什麼？", f"Explain how {it[1]} applies to your own topic: what can you borrow and what must change?",
        "1. 核心內容\n2. 與我的題目的連結\n3. 可借用的理論、方法或測量\n4. 情境差異與需要的修正\n5. 我的研究能補上的缺口", "1. Core content\n2. Link to my topic\n3. What to borrow\n4. Context differences\n5. The gap my study fills", "medium", "my topic", "apply")
    out.sort(key=lambda q: q["reason"] != "5C")  # an empirical paper opens with its 5C story
    for q in out:
        q["rubric"] = rubric_text(q["qtype"], lang)
    return {"questions": out[:8], "facts": f, "method": "rules"}


def from_paper_prompt(text: str, filename: str, lang: str) -> tuple[str, str]:
    language = "English" if lang == "en" else "Traditional Chinese (Taiwan)"
    system = ("You are an examiner for a graduate seminar. Read the paper excerpt and write 6 essay exam questions that test real understanding of THIS "
              "paper: its gap and contribution, theory and hypotheses, research design and measurement, limitations, and extension. Use the paper's own "
              f"constructs and findings; never invent results that are not in the text. Write in {language}. Reply with ONE JSON object: "
              '{"title": str, "questions": [{"text": str, "reason": str, "difficulty": "easy"|"medium"|"hard", "outline": str}]}. '
              "Each outline is a numbered answer structure, one point per line.")
    excerpt = text[:9000] + ("\n…\n" + text[-3000:] if len(text) > 12000 else "")
    return system, f"File: {filename}\n\n{excerpt}"


# ---------------------------------------------------------------- question types, rubrics and mock exams
QTYPES = {
    "explain": ("說明題", "Explain"), "compare": ("比較題", "Compare"), "critique": ("評論題", "Critique"),
    "apply": ("應用題", "Apply"), "creative": ("腦洞應用題", "Theory in an odd setting"),
}
# criterion, points, what earns them, signal words (regex) the rule-based grader looks for
RUBRICS = {
    "explain": [
        ("概念定義", 25, "正確定義題目中的關鍵概念", r"是指|定義|意指|係指|所謂|指的是|refers? to|defined as|means"),
        ("理論依據與文獻", 25, "指出理論或學者的核心主張", r"理論|學者|提出|主張|認為|研究指出|[（(][^（()）]{0,40}\d{4}[）)]|theory|argue"),
        ("分點論述", 25, "分點、有條理地回答每個子題", r"^\s*(?:\d+[.、)]|[一二三四五六]、|第[一二三四五]|首先|其次|再者|最後|first|second)"),
        ("舉例", 15, "用自己的研究或一篇文獻具體舉例", r"例如|舉例|以.{1,20}為例|比如|譬如|e\.g\.|for example|for instance"),
        ("結論", 10, "最後用一句話回答題目", r"綜上|總之|總結|結論|因此可知|in sum|in conclusion|overall"),
    ],
    "compare": [
        ("各自定義", 20, "分別定義要比較的概念", r"是指|定義|意指|係指|所謂|refers? to|defined as"),
        ("比較面向", 35, "至少三個面向的異同（目的、假設、資料、適用時機…）", r"相同|不同|差異|相較|相對於|而|反之|則|共同|都|皆|whereas|while|unlike|similar|differ"),
        ("適用時機", 20, "說明各自適合什麼情況", r"適合|適用|時機|情境|當.{1,20}時|應選|較佳|when|suitable|appropriate"),
        ("舉例", 15, "各舉一個例子", r"例如|舉例|以.{1,20}為例|比如|e\.g\.|for example"),
        ("結論", 10, "總結核心差異", r"綜上|總之|總結|結論|in sum|in conclusion"),
    ],
    "critique": [
        ("摘要研究", 20, "簡述研究問題、方法與發現", r"研究問題|目的|探討|方法|樣本|資料|發現|結果|method|sample|find"),
        ("優點", 20, "指出研究的貢獻與優點", r"優點|貢獻|優勢|值得肯定|創新|strength|contribut"),
        ("限制與批判", 35, "有理由的批判：理論、設計、測量、推論", r"限制|不足|缺點|問題|疑慮|無法|未能|然而|但|卻|limitation|weakness|however|cannot"),
        ("改善建議", 15, "具體可行的改善方式", r"建議|改善|可以|應|若能|未來研究|suggest|should|could|future"),
        ("結論", 10, "整體評價", r"綜上|總之|總結|整體而言|in sum|overall"),
    ],
    "apply": [
        ("理論核心邏輯", 25, "說明理論的核心假設與機制", r"理論|核心|假設|主張|機制|認為|theory|assum|mechanism"),
        ("對應研究情境", 30, "把理論的概念對應到研究中的變數或行動者", r"對應|相當於|代表|即|就是|扮演|在本研究|在此|corresponds?|represents?"),
        ("推導假設或預測", 25, "依理論推論出可檢驗的假設或預測", r"因此|所以|預測|推論|假設|會導致|將會|H\d|predict|hypothes|therefore|lead to"),
        ("邊界條件與限制", 10, "理論在此情境的限制或邊界", r"限制|邊界|不適用|例外|前提|然而|但|boundary|limit|however"),
        ("結論", 10, "總結理論帶來的洞見", r"綜上|總之|總結|結論|in sum|in conclusion"),
    ],
    "creative": [
        ("理論核心假設", 25, "先講清楚理論的核心假設，才能套用", r"理論|核心|假設|主張|認為|前提|theory|assum"),
        ("情境元素對應", 25, "情境中誰是誰：把角色、資源、規則對應到理論概念", r"對應|相當於|代表|就像|扮演|好比|是.{0,6}的|corresponds?|represents?|plays"),
        ("用理論推論", 25, "理論會預測會發生什麼，並說明為什麼", r"因此|所以|預測|推論|會導致|將會|可能會|結果|predict|therefore|lead to|would"),
        ("理論解釋不到之處", 15, "指出這個情境裡理論失靈或需要修正的地方", r"無法解釋|解釋不了|限制|例外|不適用|失靈|然而|但|卻|cannot explain|limit|however"),
        ("回到學術意涵", 10, "這個分析對研究或管理實務有什麼啟示", r"研究|管理|實務|意涵|啟示|延伸|implication|research|practice"),
    ],
}

THEORIES = ["代理理論", "資源基礎觀點", "社會交換理論", "制度理論", "動態能力", "交易成本理論", "利害關係人理論", "計畫行為理論",
            "社會認同理論", "高層理論", "注意力基礎觀點", "資源依賴理論", "社會網絡理論", "信號理論", "期望理論", "公平理論",
            "工作要求－資源模式", "資源保存理論", "組織學習理論", "科技接受模式"]
SCENARIOS = ["霍格華茲魔法學校換了一位新校長", "期末分組報告有一位組員一直搭便車", "你家巷口同時開了兩家同品牌手搖飲",
             "偶像團體的人氣成員宣布退團", "媽祖遶境期間各宮廟的分工與協調", "研究室 LINE 群組裡只有你在回老師訊息",
             "颱風天縣市政府決定要不要放假", "夜市某個攤位永遠大排長龍、隔壁卻沒人", "便利商店推出集點換公仔活動",
             "你的貓決定今天要不要理你", "一部 Netflix 影集決定要不要續訂第二季", "婚禮籌備時新人、雙方家長與婚顧公司的分工",
             "學校宿舍抽籤制度改成先繳費先選", "寶可夢 GO 玩家在公園聚集打團體戰", "實驗室裡只有一台高階電腦大家要輪流用"]
PAIRS = [("中介變數", "調節變數"), ("信度", "效度"), ("橫斷面研究", "縱貫研究"), ("質性研究", "量化研究"), ("改變共識", "建立共識"),
         ("不完整性", "不足性"), ("控制變數", "調節變數"), ("理論結合", "整合理論"), ("Gioia 方法", "Eisenhardt 多個案方法"),
         ("程序控制共同方法變異", "統計控制共同方法變異"), ("探索性因素分析", "驗證性因素分析"), ("聚合式混合設計", "解釋性序列設計"),
         ("內部效度", "外部效度"), ("理論抽樣", "隨機抽樣")]


def qtype_of(text: str) -> str:
    """Best guess of a question's type from its wording."""
    t = text or ""
    if re.search(r"比較|異同|差異|相較|區別|compare|contrast|differ", t, re.I):
        return "compare"
    if re.search(r"請評論|批判|critique|evaluate|作為審稿人|假設你是.{0,12}審稿人|請指出.{0,20}(?:誤差|偏誤|缺失|問題)", t, re.I):
        return "critique"
    if re.search(r"請(?:分別)?設計|如果你是研究者|假設你(?:以|要)", t):
        return "apply"
    if re.search(r"(?:以|用|運用|套用).{0,20}(?:理論|觀點|模式).{0,20}(?:分析|解釋|推導)|apply|analy[sz]e .* using", t, re.I):
        return "apply"
    return "explain"


def rubric_text(qtype: str, lang: str = "zh") -> str:
    rows = RUBRICS.get(qtype) or RUBRICS["explain"]
    return "\n".join(f"{name} | {pts} | {desc}" for name, pts, desc, _ in rows)


def parse_rubric(text: str, qtype: str = "explain") -> list[dict]:
    """Rubric lines "criterion | points | what earns them"; falls back to the type's default rubric."""
    defaults = {name: cue for name, _, _, cue in (RUBRICS.get(qtype) or RUBRICS["explain"])}
    out = []
    for line in (text or "").splitlines():
        parts = [p.strip() for p in line.split("|")]
        if len(parts) >= 2 and parts[0]:
            try:
                pts = max(0, min(100, int(float(parts[1]))))
            except ValueError:
                continue
            out.append({"name": parts[0][:40], "points": pts, "desc": (parts[2] if len(parts) > 2 else "")[:200], "cue": defaults.get(parts[0], "")})
    if not out:
        out = [{"name": n, "points": p, "desc": d, "cue": c} for n, p, d, c in (RUBRICS.get(qtype) or RUBRICS["explain"])]
    return out


def grade_rubric(question: dict, answer: str) -> dict:
    """Rule-based rubric grading. Each criterion earns its points from (a) the criterion's signal words in the answer and
    (b) how much of the answer outline the answer covers. It rewards structure and coverage; it cannot judge whether an
    argument is correct, which is why the breakdown says so."""
    qtype = question.get("qtype") or qtype_of(question.get("text", ""))
    rubric = parse_rubric(question.get("rubric") or "", qtype)
    cov = coverage(question.get("outline") or "", answer)
    text = answer or ""
    length = cov["length"]
    size = min(1.0, length / 300) if length else 0.0  # very short answers cannot earn full marks
    rows, total, possible = [], 0.0, 0
    for c in rubric:
        own = [w for w in topic_mod.tokens(c["name"] + " " + c["desc"]) if len(w) > 1]
        named = sum(1 for w in own if w in text) / len(own) if own else 0.0
        hits = len(re.findall(c["cue"], text, re.I | re.M)) if c["cue"] else 0
        cue = min(1.0, hits / 2)
        signal = max(cue, named) * 0.6 + (cov["coverage"] / 100) * 0.4
        earned = round(c["points"] * min(1.0, signal) * (0.4 + 0.6 * size))
        rows.append({"name": c["name"], "points": c["points"], "earned": earned, "desc": c["desc"],
                     "note": "" if earned >= c["points"] * 0.6 else ("未見相關論述" if earned < c["points"] * 0.3 else "可再展開")})
        total += earned
        possible += c["points"]
    score = round(100 * total / possible) if possible else cov["score"]
    return {"score": score, "breakdown": rows, "coverage": cov["coverage"], "hit": cov["hit"], "missed": cov["missed"],
            "length": length, "method": "rules", "qtype": qtype}


def grade_rubric_prompt(question: dict, answer: str, lang: str) -> tuple[str, str]:
    qtype = question.get("qtype") or qtype_of(question.get("text", ""))
    rubric = parse_rubric(question.get("rubric") or "", qtype)
    language = "English" if lang == "en" else "Traditional Chinese (Taiwan)"
    system = ("You grade a graduate essay-exam answer against a rubric, strictly but constructively. For each criterion give the points earned "
              f"(0 to its maximum) and one sentence of feedback. Judge correctness of concepts, not just keywords. Write in {language}. "
              'Reply with ONE JSON object: {"criteria": [{"name": str, "earned": int, "note": str}], "strengths": str, "gaps": str, "rewrite_tip": str}.')
    rows = "\n".join(f"- {c['name']} (max {c['points']}): {c['desc']}" for c in rubric)
    return system, f"Question: {question['text'][:2000]}\nRubric:\n{rows}\nExpected outline:\n{(question.get('outline') or '')[:2000]}\n\nAnswer:\n{answer[:8000]}"


def _pick(items: list, k: int, rng) -> list:
    seen, unique = set(), []
    for it in items:
        key = repr(it)
        if key not in seen:
            seen.add(key)
            unique.append(it)
    rng.shuffle(unique)
    return unique[:k]


def generate_typed(qtype: str, snapshot: dict, lang: str = "zh", count: int = 4, seed: int | None = None, theory: str = "", scenario: str = "") -> list[dict]:
    """Essay questions of one type, built from the workspace (theories, variables, papers, topic) and the lists above."""
    import random
    rng = random.Random(seed)
    g = snapshot.get("grounding") or {}
    own_theories = [t for t in [g.get("main_theory", "")] + [r.get("theory", "") for r in snapshot.get("relations", [])] if (t or "").strip()]
    theories = list(dict.fromkeys([theory] if theory else own_theories + THEORIES))
    variables = [v for v in snapshot.get("variables", []) if v.get("role") in ("iv", "dv", "med", "mod")]
    name = lambda v: v.get("name_zh") or v.get("name_en") or v.get("symbol")  # noqa: E731
    topic = ((snapshot.get("topic") or {}).get("title") or "").strip()
    out = []

    def add(text, outline, level="medium", reason=""):
        out.append({"text": text, "outline": outline, "difficulty": level, "reason": reason, "qtype": qtype, "rubric": rubric_text(qtype, lang)})

    if qtype == "compare":
        pairs = list(PAIRS)
        if len(variables) >= 2:
            pairs.insert(0, (name(variables[0]), name(variables[1])))
        for a, b in _pick(pairs, count, rng):
            add(f"請比較「{a}」與「{b}」：分別定義，從至少三個面向說明異同，並說明各自適用的研究情境，各舉一例。",
                f"1. 定義{a}\n2. 定義{b}\n3. 面向一：目的或核心假設的異同\n4. 面向二：資料、測量或分析方式的異同\n5. 面向三：適用時機與限制\n6. 各舉一例\n7. 結論：兩者最關鍵的差異", "medium", f"{a} vs {b}")
    elif qtype == "critique":
        papers = [p for p in snapshot.get("papers", []) if p.get("title")]
        for p in _pick(papers, count, rng) or [{"title": "一篇你熟悉的實證論文", "authors": ""}]:
            who = (p.get("authors") or "").split(";")[0].split(",")[0].strip()
            ref = f"{who} ({p.get('year') or 'n.d.'})" if who else f"「{p['title'][:60]}」"
            add(f"請評論 {ref}：簡述其研究問題、方法與發現，指出兩項優點與三項限制（理論、研究設計、測量或推論），並提出具體改善建議。",
                "1. 摘要：研究問題、理論、方法、主要發現\n2. 優點一、優點二\n3. 限制一：理論或論證\n4. 限制二：研究設計或樣本\n5. 限制三：測量或推論（如共同方法變異、因果推論）\n6. 具體改善建議\n7. 整體評價", "hard", "paper")
    elif qtype == "apply":
        pairs = [(variables[i], variables[j]) for i in range(len(variables)) for j in range(len(variables)) if variables[i].get("role") == "iv" and variables[j].get("role") in ("dv", "med")]
        for t in _pick(theories, count, rng):
            if pairs:
                x, y = rng.choice(pairs)
                text = f"請以{t}推導「{name(x)}」對「{name(y)}」的假設：說明理論的核心邏輯、兩個變數分別對應理論中的什麼概念、推導出的假設與機制，並提出一項邊界條件。"
            else:
                target = f"你的研究（{topic}）" if topic else "一個你熟悉的組織現象"
                text = f"請以{t}分析{target}：說明理論核心邏輯、對應的關鍵變數，推導出一項可檢驗的假設，並說明其邊界條件。"
            add(text, f"1. {t}的核心假設與機制\n2. 研究中的概念如何對應到理論\n3. 推導：因此 X 會如何影響 Y（寫成假設）\n4. 解釋機制（中間狀態或過程）\n5. 邊界條件或反向可能\n6. 結論", "hard", t)
    else:  # creative — the "apply this theory to something absurd" kind
        styles = [
            lambda t, s: (f"請以{t}分析「{s}」：誰是關鍵行動者、他們之間的關係對應理論中的什麼概念？依此理論會預測接下來發生什麼？這個理論在此情境解釋不到的是什麼？最後說明這個分析對管理研究的啟示。", "hard"),
            lambda t, s: (f"假如{t}的核心假設不成立，「{s}」會變成什麼樣子？請先說明該核心假設，再推演結果，並據此評論此理論的適用範圍。", "hard"),
            lambda t, s: (f"請分別用{t}與另一個你熟悉的理論，對「{s}」提出相反的預測，說明你支持哪一個，以及要怎麼蒐集資料判斷誰對。", "hard"),
            lambda t, s: (f"如果你是研究者，要用{t}把「{s}」寫成一篇研究：研究問題、自變數與依變數、一條假設、以及最可能被審稿人質疑的地方各是什麼？", "medium"),
        ]
        chosen_s = [scenario] if scenario else _pick(SCENARIOS, count, rng)
        for i in range(count):
            t = theories[i % len(theories)] if theory else rng.choice(theories)
            s = chosen_s[i % len(chosen_s)]
            text, level = styles[i % len(styles)](t, s)
            add(text, f"1. {t}的核心假設（先講清楚才能套用）\n2. 情境對應：誰是誰、什麼是資源、什麼是規則\n3. 依理論推論會發生什麼，並說明為什麼\n4. 理論在此情境解釋不到或需修正之處\n5. 回到學術：對研究或管理實務的啟示",
                level, f"{t} × {s}")
    return out[:count]  # the built-in templates are Chinese; the AI generator writes English when asked


def generate_prompt(qtype: str, snapshot: dict, lang: str, count: int, theory: str = "", scenario: str = "") -> tuple[str, str]:
    language = "English" if lang == "en" else "Traditional Chinese (Taiwan)"
    kinds = {"explain": "explain-and-discuss questions", "compare": "compare-and-contrast questions on two related concepts",
             "critique": "questions asking to critique a specific paper's design and argument",
             "apply": "questions asking to apply a named theory to the student's own research variables",
             "creative": "questions that apply a management theory to an unexpected everyday or pop-culture situation, the kind a playful professor sets "
                         "(map who is who, predict with the theory, find where the theory breaks, return to research implications)"}
    system = (f"You write graduate management essay exam questions: {count} {kinds.get(qtype, kinds['explain'])}. Each needs a numbered answer outline, "
              f"one point per line. Write in {language}. Reply with ONE JSON object: "
              '{"questions": [{"text": str, "outline": str, "difficulty": "easy"|"medium"|"hard", "reason": str}]}.')
    g = snapshot.get("grounding") or {}
    facts = [f"Thesis title: {(snapshot.get('topic') or {}).get('title', '')}", f"Main theory: {g.get('main_theory', '')}",
             "Variables: " + "; ".join(f"{v['symbol']} {v.get('name_zh') or v.get('name_en')} ({v['role']})" for v in snapshot.get("variables", [])[:12]),
             "Papers: " + " | ".join(p["title"][:100] for p in snapshot.get("papers", [])[:10])]
    if theory:
        facts.append(f"Use this theory: {theory}")
    if scenario:
        facts.append(f"Use this situation: {scenario}")
    return system, "\n".join(facts)


def build_mock(snapshot: dict, count: int = 4, minutes: int = 0, folder: str = "", mode: str = "mixed", seed: int | None = None) -> dict:
    """Choose questions for one mock paper. mixed: spread difficulty and types; weak: lowest recent scores and due reviews first;
    random: any. Returns {question_ids, minutes, title}."""
    import datetime
    import random
    rng = random.Random(seed)
    pool = [q for q in snapshot.get("questions", []) if not folder or (q.get("folder") or "") == folder]
    if not pool:
        return {"question_ids": [], "minutes": 0, "title": ""}
    count = max(1, min(count, len(pool), 10))
    today = datetime.date.today().isoformat()
    if mode == "weak":
        key = lambda q: ((q.get("review_date") or "9999") > today, q["status"] == "new", q.get("score") or 0)  # noqa: E731
        chosen = sorted(pool, key=lambda q: (key(q)[0], -1 if q["status"] != "new" else 0, q.get("score") or 0))[:count]
    elif mode == "random":
        chosen = rng.sample(pool, count)
    else:
        by_level = {lv: [q for q in pool if (q.get("difficulty") or "medium") == lv] for lv in ("easy", "medium", "hard")}
        plan = (["easy"] + ["medium"] * max(0, count - 2) + ["hard"])[:count] if count > 1 else ["medium"]
        chosen, used_types = [], set()
        for lv in plan:
            options = [q for q in (by_level.get(lv) or pool) if q not in chosen] or [q for q in pool if q not in chosen]
            options.sort(key=lambda q: ((q.get("qtype") or qtype_of(q["text"])) in used_types, rng.random()))
            pick = options[0]
            chosen.append(pick)
            used_types.add(pick.get("qtype") or qtype_of(pick["text"]))
    total = minutes or sum(q.get("minutes") or 30 for q in chosen)
    title = f"模擬考 {today}" + (f"｜{folder}" if folder else "")
    return {"question_ids": [q["id"] for q in chosen], "minutes": total, "title": title}
