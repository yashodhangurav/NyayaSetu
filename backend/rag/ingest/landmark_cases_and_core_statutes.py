"""Landmark Supreme Court of India Cases & Essential Missing Indian Statutes.

Adds comprehensive coverage of foundational Constitutional, Criminal (BNS/BNSS/BSA),
Family, Senior Citizen, Child Custody, Road Accident (MACT), Data Privacy (DPDPA),
Labour, Arbitration, Insolvency, Contract, and Tenancy/Deposit laws.
"""

from typing import List
from rag.ingest.chunker import LegalStructureChunker, StandardizedLegalChunk


def get_landmark_cases_and_core_statutes_chunks() -> List[StandardizedLegalChunk]:
    chunks: List[StandardizedLegalChunk] = []
    sc = LegalStructureChunker

    # =========================================================================
    # A. LANDMARK SUPREME COURT OF INDIA CASES (MAJOR PRECEDENTS)
    # =========================================================================

    # 1. Kesavananda Bharati v. State of Kerala (1973) 4 SCC 225
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_KESAVANANDA_001",
        case_title="Kesavananda Bharati v. State of Kerala",
        citation="(1973) 4 SCC 225",
        court="Supreme Court of India (13-Judge Constitution Bench)",
        judgment_date="1973-04-24",
        issue="Whether Parliament's amending power under Article 368 of the Constitution is unlimited or subject to implied limitations.",
        holding="Parliament may amend any part of the Constitution including Fundamental Rights, but cannot alter or destroy the 'Basic Structure' of the Constitution.",
        ratio_decidendi="The Basic Structure Doctrine places judicial review, supremacy of the Constitution, federalism, secularism, democracy, separation of powers, and fundamental freedoms beyond Parliament's amending power under Article 368.",
        topic_tags=["kesavananda bharati", "basic structure doctrine", "article 368", "constitutional amendment", "judicial review"],
    ))

    # 2. Maneka Gandhi v. Union of India (1978) 1 SCC 248
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_MANEKA_001",
        case_title="Maneka Gandhi v. Union of India",
        citation="(1978) 1 SCC 248",
        court="Supreme Court of India (7-Judge Constitution Bench)",
        judgment_date="1978-01-25",
        issue="Does 'procedure established by law' under Article 21 allow any arbitrary statutory procedure, or must it satisfy fairness and Articles 14 and 19?",
        holding="Any procedure depriving life or personal liberty under Article 21 must be fair, just, and reasonable—not fanciful, oppressive, or arbitrary—and must also satisfy Articles 14 and 19.",
        ratio_decidendi="Articles 14, 19, and 21 form an interconnected 'Golden Triangle' establishing substantive due process in Indian constitutional law and guaranteeing natural justice (audi alteram partem) before adverse state action.",
        topic_tags=["maneka gandhi", "article 21", "due process", "golden triangle", "natural justice", "passport impounding"],
    ))

    # 3. Hussainara Khatoon v. State of Bihar (1980) 1 SCC 81
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_HUSSAINARA_001",
        case_title="Hussainara Khatoon v. State of Bihar",
        citation="(1980) 1 SCC 81",
        court="Supreme Court of India",
        judgment_date="1979-03-09",
        issue="Whether prolonged detention of undertrial prisoners without trial and free legal aid violates Article 21 of the Constitution.",
        holding="Right to a speedy trial and free legal aid for indigent accused persons are integral fundamental rights under Article 21 read with Article 39A.",
        ratio_decidendi="No procedure can be 'reasonable, fair and just' under Article 21 unless it ensures reasonably expeditious trial and provides free legal services at state expense to accused unable to engage counsel due to poverty.",
        topic_tags=["hussainara khatoon", "speedy trial", "undertrial prisoners", "free legal aid", "article 21", "article 39a"],
    ))

    # 4. Mohd. Ahmed Khan v. Shah Bano Begum (1985) 2 SCC 556
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_SHAHBANO_001",
        case_title="Mohd. Ahmed Khan v. Shah Bano Begum",
        citation="(1985) 2 SCC 556",
        court="Supreme Court of India (5-Judge Constitution Bench)",
        judgment_date="1985-04-23",
        issue="Whether a divorced Muslim woman unable to maintain herself is entitled to claim maintenance beyond iddat under secular criminal law (CrPC 125 / now Section 144 BNSS).",
        holding="Secular maintenance provisions (formerly Section 125 CrPC, now Section 144 BNSS, 2023) apply to all citizens irrespective of religion, including divorced Muslim women unable to maintain themselves.",
        ratio_decidendi="Statutory maintenance to prevent vagrancy and destitution overrides conflicting personal law limits; payment of Mahr does not absolve a husband of maintenance obligations where the divorced wife cannot sustain herself.",
        topic_tags=["shah bano", "muslim women maintenance", "divorced muslim wife", "section 144 bnss", "section 125 crpc", "iddat"],
    ))

    # 5. Olga Tellis v. Bombay Municipal Corporation (1985) 3 SCC 545
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_OLGATELLIS_001",
        case_title="Olga Tellis v. Bombay Municipal Corporation",
        citation="(1985) 3 SCC 545",
        court="Supreme Court of India (5-Judge Constitution Bench)",
        judgment_date="1985-07-10",
        issue="Does the right to life under Article 21 encompass the right to livelihood and require fair procedure before municipal eviction?",
        holding="Right to life under Article 21 includes the right to livelihood; public authorities cannot evict pavement or slum dwellers arbitrarily without fair notice and opportunity to be heard.",
        ratio_decidendi="Depriving a person of livelihood effectively deprives them of life; while municipalities may clear public spaces, eviction procedures must comply with natural justice and reasonableness.",
        topic_tags=["olga tellis", "right to livelihood", "article 21", "slum eviction", "municipal notice", "natural justice"],
    ))

    # 6. M.C. Mehta v. Union of India (Oleum Gas Leak) (1987) 1 SCC 395
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_MCMEHTA_001",
        case_title="M.C. Mehta v. Union of India (Oleum Gas Leak)",
        citation="(1987) 1 SCC 395",
        court="Supreme Court of India (5-Judge Constitution Bench)",
        judgment_date="1986-12-20",
        issue="What standard of tortious liability applies to enterprises engaged in hazardous or inherently dangerous industrial activities?",
        holding="Hazardous enterprises bear 'Absolute Liability' without exceptions for harm caused by escape of dangerous substances, and compensation scales with the enterprise's capacity.",
        ratio_decidendi="Unlike the Rylands v. Fletcher strict liability rule, Absolute Liability permits no defences (such as act of God or third-party sabotage) and embeds the 'Polluter Pays' principle under Article 21.",
        topic_tags=["mc mehta", "absolute liability", "environmental law", "polluter pays", "hazardous industry", "industrial disaster"],
    ))

    # 7. Indra Sawhney v. Union of India (1992) Supp (3) SCC 217
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_INDRASAWHNEY_001",
        case_title="Indra Sawhney v. Union of India",
        citation="(1992) Supp (3) SCC 217",
        court="Supreme Court of India (9-Judge Constitution Bench)",
        judgment_date="1992-11-16",
        issue="What are the constitutional scope and limits of reservation for backward classes in public employment under Article 16(4)?",
        holding="Upheld 27% OBC reservation subject to exclusion of the 'creamy layer', no reservation in promotions (subsequently modified via Article 16(4A)), and an ordinary 50% ceiling on total vertical reservations.",
        ratio_decidendi="Article 16(4) is an enabling facet of substantive equality under Article 14; backwardness cannot rest solely on economic criteria, and reservation must balance efficiency of administration under Article 335.",
        topic_tags=["indra sawhney", "mandal commission", "50 percent ceiling", "creamy layer", "obc reservation", "article 16"],
    ))

    # 8. S.R. Bommai v. Union of India (1994) 3 SCC 1
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_BOMMAI_001",
        case_title="S.R. Bommai v. Union of India",
        citation="(1994) 3 SCC 1",
        court="Supreme Court of India (9-Judge Constitution Bench)",
        judgment_date="1994-03-11",
        issue="Is the President's proclamation of State Emergency under Article 356 subject to judicial review?",
        holding="Proclamations under Article 356 are subject to judicial review on grounds of mala fides or extraneous material, and floor test in the Legislative Assembly is the sole proper test of majority.",
        ratio_decidendi="Federalism and secularism are part of the Basic Structure of the Constitution; a Legislative Assembly cannot be dissolved before Parliamentary approval of the Article 356 proclamation.",
        topic_tags=["sr bommai", "article 356", "presidents rule", "federalism", "secularism", "floor test"],
    ))

    # 9. Indian Medical Association v. V.P. Shantha (1995) 6 SCC 651
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_VPSHANTHA_001",
        case_title="Indian Medical Association v. V.P. Shantha",
        citation="(1995) 6 SCC 651",
        court="Supreme Court of India (3-Judge Bench)",
        judgment_date="1995-11-13",
        issue="Do medical services rendered by doctors and private hospitals fall within the ambit of 'service' under the Consumer Protection Act?",
        holding="Medical services rendered for consideration (payment) by private doctors, nursing homes, and hospitals constitute 'service' under the Consumer Protection Act, making medical negligence actionable before Consumer Commissions.",
        ratio_decidendi="Only services rendered entirely free of charge to all patients (such as charitable or government hospitals charging no fees at all) fall outside consumer jurisdiction; paying patients and insurance-covered patients may claim consumer compensation.",
        topic_tags=["vp shantha", "medical negligence consumer", "hospital deficiency", "doctor consumer complaint"],
    ))

    # 10. Vishaka v. State of Rajasthan (1997) 6 SCC 241
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_VISHAKA_001",
        case_title="Vishaka v. State of Rajasthan",
        citation="(1997) 6 SCC 241",
        court="Supreme Court of India (3-Judge Bench)",
        judgment_date="1997-08-13",
        issue="What legal safeguards protect working women against sexual harassment at the workplace in the absence of enacted legislation?",
        holding="Laid down binding Vishaka Guidelines making employers legally duty-bound to prevent, prohibit, and redress workplace sexual harassment through Complaints Committees (later codified in the POSH Act, 2013).",
        ratio_decidendi="Workplace sexual harassment violates Fundamental Rights to gender equality, life, dignity, and safe profession under Articles 14, 15, 19(1)(g), and 21; international conventions like CEDAW inform domestic rights under Article 32.",
        topic_tags=["vishaka guidelines", "workplace sexual harassment", "posh", "internal committee", "women safety at work"],
    ))

    # 11. Shayara Bano v. Union of India (2017) 9 SCC 1
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_SHAYARABANO_001",
        case_title="Shayara Bano v. Union of India",
        citation="(2017) 9 SCC 1",
        court="Supreme Court of India (5-Judge Constitution Bench)",
        judgment_date="2017-08-22",
        issue="Is instant triple talaq (talaq-e-biddat) constitutionally valid or protected as an essential religious practice under Article 25?",
        holding="Set aside instant triple talaq (talaq-e-biddat) as unconstitutional, manifestly arbitrary, and not an essential religious practice of Islam; subsequently criminalised under the Muslim Women (Protection of Rights on Marriage) Act, 2019.",
        ratio_decidendi="Manifest arbitrariness violates Article 14; a practice permitting irrevocable unilateral divorce instantaneously without reconciliation efforts cannot survive constitutional scrutiny.",
        topic_tags=["shayara bano", "triple talaq", "talaq e biddat", "manifest arbitrariness", "muslim marriage", "article 14"],
    ))

    # 12. Amardeep Singh v. Harveen Kaur (2017) 8 SCC 746
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_AMARDEEP_001",
        case_title="Amardeep Singh v. Harveen Kaur",
        citation="(2017) 8 SCC 746",
        court="Supreme Court of India",
        judgment_date="2017-09-12",
        issue="Is the six-month cooling-off period under Section 13B(2) of the Hindu Marriage Act, 1955 mandatory or directory?",
        holding="The six-month statutory cooling-off period under Section 13B(2) HMA is directory, not mandatory, and Family Courts may waive it where parties have genuinely settled all issues and lived apart for over 18 months.",
        ratio_decidendi="Where reconciliation has failed despite mediation and all terms of alimony, custody, and property are settled, forcing parties to wait prolongs agony; Courts may waive the 6-month period on an application filed after one week of first motion.",
        topic_tags=["amardeep singh", "cooling off waiver", "mutual consent divorce", "section 13b hma", "6 months waiver"],
    ))

    # 13. Navtej Singh Johar v. Union of India (2018) 10 SCC 1
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_NAVTEJ_001",
        case_title="Navtej Singh Johar v. Union of India",
        citation="(2018) 10 SCC 1",
        court="Supreme Court of India (5-Judge Constitution Bench)",
        judgment_date="2018-09-06",
        issue="Whether criminalisation of consensual private sexual acts between adults under Section 377 IPC violated Articles 14, 15, 19, and 21.",
        holding="Struck down Section 377 IPC insofar as it criminalised consensual sexual conduct between adults in private, affirming constitutional morality, dignity, privacy, and equal protection for LGBTQ+ citizens.",
        ratio_decidendi="Constitutional morality prevails over societal prejudice; sexual orientation is an innate aspect of privacy and autonomy under Articles 14, 15, 19(1)(a), and 21 (non-consensual acts and offences against minors remain punishable).",
        topic_tags=["navtej singh johar", "lgbtq rights", "section 377", "constitutional morality", "privacy autonomy"],
    ))

    # 14. Sushila Aggarwal v. State (NCT of Delhi) (2020) 5 SCC 1
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_SUSHILA_001",
        case_title="Sushila Aggarwal v. State (NCT of Delhi)",
        citation="(2020) 5 SCC 1",
        court="Supreme Court of India (5-Judge Constitution Bench)",
        judgment_date="2020-01-29",
        issue="Should anticipatory bail protection be restricted to a fixed duration or expire automatically upon filing of a chargesheet/summons?",
        holding="Anticipatory bail granted under Section 438 CrPC (now Section 482 BNSS, 2023) should not invariably be limited to a fixed period and can ordinarily continue until conclusion of trial unless special conditions justify restriction.",
        ratio_decidendi="Courts retain discretion to impose reasonable conditions for cooperation with investigation, and filing of a chargesheet does not automatically extinguish pre-arrest bail protection.",
        topic_tags=["sushila aggarwal", "anticipatory bail duration", "section 482 bnss", "section 438 crpc", "pre arrest bail"],
    ))

    # 15. Satender Kumar Antil v. CBI (2022) 10 SCC 51
    chunks.append(sc.chunk_judgment_summary(
        source_id="SRC_CASE_SATENDER_001",
        case_title="Satender Kumar Antil v. CBI",
        citation="(2022) 10 SCC 51",
        court="Supreme Court of India",
        judgment_date="2022-07-11",
        issue="What binding bail guidelines govern trial courts when accused appear on summons or were not arrested during investigation?",
        holding="Reaffirmed 'Bail is the rule, jail is the exception'; directed strict compliance with Section 41/41A CrPC (now Section 35 BNSS), prompt disposal of bail applications within 2 weeks, and avoidance of mechanical custody on chargesheet filing.",
        ratio_decidendi="Investigating agencies and Magistrates must avoid unnecessary pre-trial incarceration in offences punishable up to 7 years; non-compliance with notice of appearance guidelines entitles accused to bail.",
        topic_tags=["satender kumar antil", "bail is the rule", "regular bail", "section 35 bnss", "chargesheet bail"],
    ))

    # =========================================================================
    # B. ESSENTIAL UPDATED CENTRAL & STATE STATUTES
    # =========================================================================

    # 16. Constitution of India: Article 14 & Article 19, Article 32 & 226
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_CONST_002",
        act="Constitution of India, 1950",
        short_code="CONST",
        section="Articles 14 & 19",
        clause_heading="Right to Equality and Fundamental Freedoms",
        section_text="""Article 14 guarantees that the State shall not deny to any person equality before the law or the equal protection of the laws within the territory of India, prohibiting arbitrary or discriminatory state action.
Article 19(1) guarantees all citizens six fundamental freedoms: (a) freedom of speech and expression; (b) to assemble peaceably and without arms; (c) to form associations, unions or co-operative societies; (d) to move freely throughout India; (e) to reside and settle in any part of India; and (g) to practise any profession, or to carry on any occupation, trade or business, subject only to reasonable statutory restrictions.""",
        chapter="Part III: Fundamental Rights",
        topic_tags=["equality", "article 14", "article 19", "freedom of speech", "fundamental rights", "discrimination"],
    ))
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_CONST_003",
        act="Constitution of India, 1950",
        short_code="CONST",
        section="Articles 32 & 226",
        clause_heading="Writ Jurisdiction of the Supreme Court and High Courts",
        section_text="""Article 32 guarantees the right to move the Supreme Court by appropriate proceedings for the enforcement of Fundamental Rights, empowering the Court to issue directions, orders, or writs including Habeas Corpus (against unlawful detention), Mandamus (commanding a public duty), Prohibition, Quo Warranto, and Certiorari (quashing illegal orders).
Article 226 empowers every High Court throughout its territory to issue the same five writs both for enforcement of Fundamental Rights and for 'any other purpose' (enforcement of statutory or legal rights against public authorities).""",
        chapter="Part III & Part VI: Constitutional Remedies",
        topic_tags=["writ petition", "article 32", "article 226", "habeas corpus", "mandamus", "certiorari", "high court writ"],
    ))

    # 17. Motor Vehicles Act, 1988 (as amended 2019): Sections 164 & 166 (MACT)
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_MVA_002",
        act="Motor Vehicles Act, 1988",
        short_code="MV_ACT_1988",
        section="Section 164 & Section 166",
        clause_heading="MACT Road Accident Compensation, No-Fault Liability & 6-Month Claim Period",
        section_text="""Section 164 (No-Fault Liability, inserted by 2019 Amendment): The owner of the motor vehicle or the authorised insurer shall be liable to pay compensation of five lakh rupees (₹5,00,000) in case of death or two lakh fifty thousand rupees (₹2,50,000) in case of grievous hurt due to any accident arising out of the use of motor vehicle, without requiring proof of negligence.
Section 166 (Application for Compensation before MACT): An injured victim or legal representatives of a deceased victim may apply to the Motor Accidents Claims Tribunal (MACT) having jurisdiction over the accident site, claimant's residence/business, or defendant's residence. Under Section 166(3), no application for compensation shall be entertained unless it is made within six months of the occurrence of the accident. Police must submit the Detailed Accident Report (DAR) to the Tribunal under Section 159.""",
        chapter="Chapter XI & XII: Motor Accidents Claims Tribunals",
        effective_date="2022-04-01",
        topic_tags=["mact", "motor accident compensation", "section 166", "section 164", "road accident claim", "third party insurance", "6 months limitation"],
    ))

    # 18. Maintenance and Welfare of Parents and Senior Citizens Act, 2007
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_SENIOR_001",
        act="Maintenance and Welfare of Parents and Senior Citizens Act, 2007",
        short_code="MWPSC_2007",
        section="Sections 4, 5 & 23",
        clause_heading="Senior Citizen Maintenance Tribunal & Cancellation of Property Transfer",
        section_text="""Section 4 & 5: A senior citizen (aged 60 years or above) or parent who is unable to maintain themselves out of their own earning or property is entitled to apply to the Maintenance Tribunal (presided over by the Assistant Commissioner / Sub-Divisional Officer) for monthly maintenance against adult children or relatives possessing/inheriting their property. Tribunals must dispose of applications ordinarily within 90 days.
Section 23 (Transfer of Property to be Void in Certain Circumstances): Where any senior citizen has transferred property by way of gift or otherwise subject to the condition that the transferee shall provide basic amenities and basic physical needs, and the transferee refuses or fails to provide such amenities and needs, the transfer of property shall be deemed to have been made by fraud, coercion, or undue influence and may be declared void by the Maintenance Tribunal.""",
        chapter="Chapter II & V: Maintenance & Protection of Life and Property",
        topic_tags=["senior citizen maintenance", "parents maintenance tribunal", "section 23 gift deed cancellation", "elderly rights", "neglect of parents"],
    ))

    # 19. BNSS 2023 Section 144 (Maintenance) & Section 479/480 (Bail)
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_BNSS_002",
        act="Bharatiya Nagarik Suraksha Sanhita, 2023",
        short_code="BNSS",
        section="Section 144",
        clause_heading="Order for Maintenance of Wives, Children and Parents (Replaces Section 125 CrPC)",
        section_text="""If any person having sufficient means neglects or refuses to maintain—(a) his wife, unable to maintain herself; or (b) his legitimate or illegitimate child, whether married or not, unable to maintain itself; or (c) his legitimate or illegitimate child (not being a married daughter) who has attained majority, where such child is by reason of physical or mental abnormality or injury unable to maintain itself; or (d) his father or mother, unable to maintain himself or herself, a Magistrate of the first class (or Family Court) may order such person to make a monthly allowance for maintenance, including interim maintenance and expenses of proceedings, ordinarily disposed within sixty days from service of notice.""",
        chapter="Chapter X: Order for Maintenance of Wives, Children and Parents",
        effective_date="2024-07-01",
        topic_tags=["section 144 bnss", "section 125 crpc replacement", "wife maintenance", "child support", "parents maintenance", "interim maintenance"],
    ))
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_BNSS_003",
        act="Bharatiya Nagarik Suraksha Sanhita, 2023",
        short_code="BNSS",
        section="Sections 479 & 480",
        clause_heading="Maximum Detention for Undertrial Prisoners & Regular Bail in Non-Bailable Offences",
        section_text="""Section 479 (Maximum period for which an undertrial prisoner can be detained — replaces Section 436A CrPC): Where a person has undergone detention during investigation, inquiry or trial for a period extending up to one-half of the maximum period of imprisonment specified for that offence (or one-third for a first-time offender who has never been convicted of any offence in the past), he shall be released by the Court on bail.
Section 480 (When bail may be taken in case of non-bailable offence — replaces Section 437 CrPC): Courts may grant regular bail in non-bailable cases subject to statutory conditions, and women, minors under 16, or sick/infirm persons receive special statutory consideration for bail.""",
        chapter="Chapter XXXV: Provisions as to Bail and Bonds",
        effective_date="2024-07-01",
        topic_tags=["regular bail", "section 480 bnss", "section 479 bnss", "undertrial release", "436a crpc replacement", "437 crpc replacement"],
    ))

    # 20. BNS 2023 Common Offences: Hurt, Criminal Breach of Trust, Intimidation, Defamation
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_BNS_002",
        act="Bharatiya Nyaya Sanhita, 2023",
        short_code="BNS",
        section="Sections 115 & 117",
        clause_heading="Voluntarily Causing Hurt and Grievous Hurt (Replaces IPC 323 & 325)",
        section_text="""Section 115(2) (Replaces Section 323 IPC): Whoever voluntarily causes hurt shall be punished with imprisonment for a term which may extend to one year, or with fine which may extend to ten thousand rupees, or with both.
Section 117(2) (Replaces Section 325 IPC): Whoever voluntarily causes grievous hurt (including permanent privation of sight/hearing, fracture or dislocation of bone/tooth, emasculation, or life-endangering injury) shall be punished with imprisonment for a term which may extend to seven years, and shall also be liable to fine.""",
        chapter="Chapter VI: Offences Affecting the Human Body",
        effective_date="2024-07-01",
        topic_tags=["assault", "hurt", "grievous hurt", "section 115 bns", "section 117 bns", "ipc 323 replacement", "physical attack"],
    ))
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_BNS_003",
        act="Bharatiya Nyaya Sanhita, 2023",
        short_code="BNS",
        section="Section 316",
        clause_heading="Criminal Breach of Trust (Replaces IPC 405 & 406)",
        section_text="""Whoever, being in any manner entrusted with property, or with any dominion over property, dishonestly misappropriates or converts to his own use that property, or dishonestly uses or disposes of that property in violation of any direction of law or legal contract, commits criminal breach of trust. Under Section 316(2), punishment extends up to five years imprisonment, or fine, or both (and higher penalties apply to carriers, clerks/employees, public servants, or bankers).""",
        chapter="Chapter XVII: Offences Against Property",
        effective_date="2024-07-01",
        topic_tags=["criminal breach of trust", "misappropriation", "section 316 bns", "ipc 406 replacement", "entrusted property"],
    ))
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_BNS_004",
        act="Bharatiya Nyaya Sanhita, 2023",
        short_code="BNS",
        section="Sections 351 & 356",
        clause_heading="Criminal Intimidation and Defamation (Replaces IPC 506 & 499/500)",
        section_text="""Section 351 (Criminal Intimidation — replaces IPC 503/506): Whoever threatens another with injury to person, reputation, or property with intent to cause alarm or compel an act they are not legally bound to do commits criminal intimidation, punishable up to two years (or up to seven years if threat is to cause death, grievous hurt, or destruction of property by fire).
Section 356 (Defamation — replaces IPC 499/500): Making or publishing any imputation concerning any person intending to harm their reputation (subject to truth for public good and fair comment exceptions) is punishable with simple imprisonment up to two years, fine, both, or community service.""",
        chapter="Chapter XIX: Criminal Intimidation, Insult, Annoyance and Defamation",
        effective_date="2024-07-01",
        topic_tags=["criminal intimidation", "threat", "defamation", "section 351 bns", "section 356 bns", "ipc 506 replacement", "ipc 500 replacement"],
    ))

    # 21. Child Custody & Guardianship (HMGA 1956 + Guardians and Wards Act 1890)
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_FAMILY_CUSTODY_001",
        act="Hindu Minority and Guardianship Act, 1956 & Guardians and Wards Act, 1890",
        short_code="GWA_HMGA",
        section="Section 6 & 13 HMGA; Sections 7 & 17 GWA",
        clause_heading="Child Custody, Natural Guardianship & Paramount Welfare of the Minor",
        section_text="""Section 13 of the Hindu Minority and Guardianship Act, 1956 mandates that in the appointment or declaration of any person as guardian of a Hindu minor, the welfare of the minor shall be the paramount consideration. Under Section 6(a), the custody of a minor who has not completed the age of five years shall ordinarily be with the mother.
Under Sections 7 and 17 of the secular Guardians and Wards Act, 1890 (applicable across communities), Family Courts determine custody and visitation solely on the minor's welfare, safety, education, emotional stability, and intelligent preference if old enough to form one, rather than strictly parental financial superiority.""",
        chapter="Custody & Guardianship Jurisdiction",
        topic_tags=["child custody", "guardianship", "welfare of minor", "mother custody under 5 years", "visitation rights", "family court custody"],
    ))

    # 22. Security Deposit Refund & Tenancy Rights (Karnataka Rent Act, 1999 & TPA Sec 108)
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_TENANCY_DEPOSIT_001",
        act="Karnataka Rent Act, 1999 & Transfer of Property Act, 1882",
        short_code="KRA_TPA_DEPOSIT",
        section="Section 108(q) TPA & Karnataka Rent Rules",
        clause_heading="Security Deposit Refund, Normal Wear-and-Tear & Unlawful Landlord Deductions",
        section_text="""Upon termination of tenancy and peaceful handover of keys/possession under Section 108(q) of the Transfer of Property Act, 1882, the landlord is legally obligated to refund the tenant's refundable security deposit after deducting only verified arrears of rent, unpaid utility bills, or documented physical damage beyond normal wear and tear.
A landlord cannot arbitrarily forfeit an entire security deposit without itemised repair invoices or impose exorbitant arbitrary painting deductions unless explicitly agreed in a valid lease agreement. If a landlord withholds the deposit, the tenant may issue a written legal notice demanding refund with interest and initiate summary recovery before the Rent Court / Civil Court.""",
        chapter="Tenancy Rights & Deposit Recovery",
        jurisdiction="Karnataka (State)",
        topic_tags=["security deposit refund", "landlord not returning deposit", "tenant deposit", "wear and tear deduction", "rent advance recovery"],
    ))

    # 23. Digital Personal Data Protection Act, 2023 (DPDPA)
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_DPDPA_001",
        act="Digital Personal Data Protection Act, 2023",
        short_code="DPDPA_2023",
        section="Sections 4, 6 & 11–13",
        clause_heading="Consent, Right to Access, Correction, Erasure & Grievance Redressal",
        section_text="""Section 4 & 6: Personal data may be processed only for a lawful purpose upon free, specific, informed, unconditional, and unambiguous consent with a clear itemised notice, and the Data Principal has the right to withdraw consent at any time as easily as it was given.
Sections 11 to 13: Every citizen (Data Principal) has the statutory right to obtain a summary of personal data processed, seek correction, completion, updating, and erasure of personal data once the specified purpose is no longer served, and obtain grievance redressal from the Data Fiduciary's Grievance Officer before escalating to the Data Protection Board of India.""",
        chapter="Chapter II & III: Obligations of Data Fiduciary & Rights of Data Principal",
        effective_date="2023-08-11",
        topic_tags=["dpdpa 2023", "data privacy", "personal data protection", "right to erasure", "consent withdrawal", "data fiduciary"],
    ))

    # 24. Labour & Maternity: Industrial Disputes Act Sec 25F, Code on Wages, Maternity Benefit Act Sec 5
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_LABOUR_002",
        act="Industrial Disputes Act, 1947 & Code on Wages, 2019",
        short_code="IDA_WAGES",
        section="Section 25F IDA & Section 17 Code on Wages",
        clause_heading="Wrongful Termination, Retrenchment Compensation & Timely Payment of Unpaid Salary",
        section_text="""Section 25F of the Industrial Disputes Act, 1947 prohibits retrenchment of any workman who has been in continuous service for not less than one year unless: (a) one month's notice in writing indicating reasons or wages in lieu of notice is given; and (b) retrenchment compensation equivalent to 15 days' average pay for every completed year of continuous service is paid at the time of retrenchment. Termination without complying with Section 25F is void ab initio, entitling the employee to reinstatement or compensation before the Labour Court.
For unpaid wages or full-and-final settlement delays after resignation/termination, employees may claim recovery with compensation before the Labour Commissioner / Authority under the Payment of Wages Act / Code on Wages, 2019.""",
        chapter="Termination & Wage Protection",
        topic_tags=["wrongful termination", "retrenchment compensation", "section 25f", "unpaid salary", "notice pay", "labour commissioner"],
    ))
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_MATERNITY_001",
        act="Maternity Benefit Act, 1961 (as amended in 2017)",
        short_code="MBA_1961",
        section="Section 5 & Section 12",
        clause_heading="26 Weeks Paid Maternity Leave & Protection Against Dismissal During Leave",
        section_text="""Under Section 5 (as amended in 2017), every woman employee who has worked for at least 80 days in the 12 months preceding her expected delivery is entitled to 26 weeks of paid maternity benefit (up to 8 weeks before delivery) for her first two surviving children, and 12 weeks for subsequent children or adoptive/commissioning mothers (12 weeks from handover of child below 3 months).
Under Section 12, it is unlawful for an employer to discharge or dismiss a woman during absence on maternity leave, or give notice of dismissal expiring during such absence.""",
        chapter="Maternity Protection",
        topic_tags=["maternity leave", "26 weeks maternity", "dismissal during pregnancy", "maternity benefit act"],
    ))

    # 25. Dowry Prohibition Act, 1961 & POCSO Act, 2012
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_DOWRY_001",
        act="Dowry Prohibition Act, 1961",
        short_code="DPA_1961",
        section="Sections 3 & 4",
        clause_heading="Penalty for Giving, Taking or Demanding Dowry",
        section_text="""Section 3: Any person who gives, takes, or abets the giving or taking of dowry shall be punishable with imprisonment for a term not less than five years, and with fine not less than fifteen thousand rupees or the amount of the value of such dowry, whichever is more (customary presents without demand are recorded in a list per statutory rules).
Section 4: Demanding dowry directly or indirectly from parents or relatives of a bride or bridegroom is punishable with imprisonment from six months up to two years and fine up to ten thousand rupees. Read alongside Section 85 BNS (formerly 498A IPC) and Section 80 BNS (dowry death).""",
        chapter="Dowry Offences",
        topic_tags=["dowry prohibition", "dowry demand", "section 3 dowry act", "section 4 dowry", "cruelty dowry"],
    ))
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_POCSO_001",
        act="Protection of Children from Sexual Offences (POCSO) Act, 2012",
        short_code="POCSO_2012",
        section="Sections 3, 19 & 24",
        clause_heading="Mandatory Reporting, Child-Friendly Recording & Protection of Minors Under 18",
        section_text="""POCSO protects every person below 18 years of age from sexual assault, sexual harassment, and pornography with stringent non-bailable penalties (including life imprisonment for aggravated penetrative assault).
Section 19 mandates any person (including doctors, teachers, and parents) having apprehension or knowledge of a POCSO offence to report it to the Special Juvenile Police Unit (SJPU) or local police; failure to report is punishable under Section 21. Section 24 requires the child's statement to be recorded at their residence or a comfortable place by a woman police officer not in uniform, protecting the child's identity under Section 23.""",
        chapter="Child Protection",
        topic_tags=["pocso", "child abuse", "minor protection", "mandatory reporting", "childline 1098"],
    ))

    # 26. Arbitration & Conciliation Act, 1996 & Indian Contract Act, 1872 (Breach & Damages)
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_ARB_001",
        act="Arbitration and Conciliation Act, 1996",
        short_code="ARB_1996",
        section="Sections 7, 11 & 34",
        clause_heading="Arbitration Agreement, Court Appointment of Arbitrator & Setting Aside Award",
        section_text="""Section 7 & 8: Where a valid written arbitration clause exists in a contract, civil courts must refer the dispute to arbitration rather than proceeding with a civil suit.
Section 11: If a party refuses or fails to appoint an arbitrator within 30 days of a Section 21 invocation notice, the aggrieved party may petition the High Court (or Supreme Court in international commercial arbitration) to appoint an independent arbitrator.
Section 34: An arbitral award may be challenged before the Court within 3 months (extendable by 30 days on sufficient cause) strictly on limited statutory grounds such as incapacity, invalid agreement, denial of natural justice, or conflict with public policy of India.""",
        chapter="Domestic Arbitration",
        topic_tags=["arbitration", "arbitration clause", "section 11 arbitrator", "section 34 challenge award", "commercial dispute"],
    ))
    chunks.extend(sc.chunk_statute_section(
        source_id="SRC_ICA_002",
        act="Indian Contract Act, 1872",
        short_code="ICA_1872",
        section="Sections 10, 73 & 74",
        clause_heading="Enforceable Agreements, Compensation for Breach of Contract & Liquidated Damages",
        section_text="""Section 10: All agreements are enforceable contracts if made by the free consent of competent parties, for a lawful consideration and with a lawful object, and not expressly declared void.
Section 73 & 74: When a contract is broken, the injured party is entitled to receive compensation for any loss or damage which naturally arose in the usual course of things from such breach, or which the parties knew was likely to result from it. Even where a contract specifies a penalty or liquidated damages clause (Section 74), the court awards reasonable compensation not exceeding the named sum.""",
        chapter="Chapter VI: Consequences of Breach of Contract",
        topic_tags=["breach of contract", "section 73 contract act", "section 74 damages", "liquidated damages", "contract compensation"],
    ))

    return chunks
