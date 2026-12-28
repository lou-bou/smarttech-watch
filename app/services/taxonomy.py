"""Connaissances du domaine : Sujet 5, données synthétiques et data augmentation.

Les thèmes reprennent les quatre fonctionnalités attendues dans l'énoncé. Ils servent
à initialiser la base ; le spécialiste modifie ensuite les mots-clés depuis l'interface.
"""

THEMES = {
    "Génération à grande échelle": {
        "description": "Algorithmes et plateformes pour créer rapidement de grands volumes "
                       "de lignes synthétiques (tests de charge, entraînement).",
        "keywords": {
            "synthetic data generation": 3, "tabular data generation": 3,
            "synthetic tabular data": 3, "tabular diffusion": 3, "tabular gan": 3,
            "ctgan": 3, "tvae": 3, "tabddpm": 3, "synthetic data generator": 3,
            "synthetic data platform": 3, "generate synthetic data": 3,
            "synthetic data": 1, "synthetic dataset": 1, "synthetic records": 2,
            "synthetic time series": 2, "relational synthetic data": 3,
            "test data": 1, "scalable": 1, "large-scale": 1, "generative model": 1,
            "diffusion model": 1, "copula": 1, "sdk": 1, "nouvelle version": 3,
        },
    },
    "Fidélité et vie privée": {
        "description": "Métriques de validation : similitude statistique, score d'anonymat, "
                       "risque de réidentification.",
        "keywords": {
            "privacy-preserving synthetic data": 3, "private synthetic data": 3,
            "synthetic data quality": 3, "synthetic data evaluation": 3,
            "re-identification": 3, "reidentification": 3, "membership inference": 3,
            "differential privacy": 3, "differentially private": 3,
            "distance to closest record": 3, "train on synthetic": 3, "disclosure risk": 3,
            "privacy": 2, "fidelity": 2, "anonymization": 2, "anonymisation": 2,
            "anonymized": 2, "k-anonymity": 2, "statistical similarity": 2,
            "gdpr": 2, "personal data": 2, "memorization": 1, "utility": 1, "leakage": 1,
            "fairness": 2, "benchmark": 1, "evaluation": 1, "quality": 1,
        },
    },
    "Cas d'usage sectoriels": {
        "description": "Retours d'expérience dans les secteurs régulés : banque, santé, "
                       "assurance, télécoms.",
        "keywords": {
            "synthetic patient": 3, "synthetic health data": 3, "synthetic medical": 3,
            "synthetic financial": 3, "synthetic transactions": 3, "synthetic ehr": 3,
            "electronic health records": 2, "clinical trial": 2, "clinical": 2,
            "healthcare": 2, "patient": 2, "hospital": 2, "medical": 2, "bank": 2,
            "banking": 2, "financial services": 2, "fraud detection": 2, "fraud": 2,
            "insurance": 2, "insurer": 2, "telecom": 2, "case study": 1, "regulated": 1,
            "finance": 2, "health": 2, "telco": 2, "5g": 2, "cancer": 2, "oncology": 2,
            "radiology": 2, "medicine": 2, "cohort": 1, "actuary": 2, "actuarial": 2,
        },
    },
    "Data Augmentation": {
        "description": "Nouveaux générateurs de données d'entraînement pour les pipelines "
                       "Big Data et le machine learning.",
        "keywords": {
            "data augmentation": 3, "augmentation method": 3, "image augmentation": 3,
            "text augmentation": 3, "augmented data": 2, "synthetic training data": 3,
            "augmentation": 2, "oversampling": 2, "smote": 3, "mixup": 3, "cutmix": 3,
            "class imbalance": 2, "imbalanced data": 2, "minority class": 2,
            "low-resource": 1, "few-shot": 1, "training data": 1, "training set": 1,
        },
    },
}

GENERAL_THEME = "Génération à grande échelle"

# Au moins un de ces termes (ou une technologie surveillée) doit apparaître pour qu'un
# article soit dans le sujet. "\w*" couvre pluriels et variantes.
CORE_PATTERNS = [
    r"synthetic (?:\w+[ -]){0,3}?(?:data|datasets?|records?|patients?|tables?|tabular|"
    r"populations?|samples?|cohorts?|transactions?|images?|ehrs?|time series|traces?|traffic|augmentation)",
    r"network traffic (?:generation|synthesis)",
    r"synthetically generated", r"artificial(?:ly generated)? data",
    r"data augmentation\w*", r"augmented (?:data|datasets?|samples?)",
    r"(?:image|text|tabular|audio|time series|dataset) augmentation",
    r"tabular (?:data )?(?:generation|synthesis|diffusion|gans?|generative)",
    r"(?:generation|synthesis|generating|synthesi[sz]ing) (?:of )?tabular",
    r"donn[ée]es synth[ée]tiques", r"augmentation de donn[ée]es",
]

# Technologies citées dans l'énoncé, puis écosystème proche. "strong" : le nom suffit
# à lui seul pour rattacher l'article au sujet.
TECHNOLOGIES = {
    "Gretel": {"pattern": r"gretel(?:\.ai|[ -]ai|[ -]synthetics)?", "type": "Plateforme", "strong": True},
    "MOSTLY AI": {"pattern": r"mostly[ -]?ai|mostlyai", "type": "Plateforme", "strong": True},
    "YData": {"pattern": r"ydata(?:[ -]\w+)?", "type": "Plateforme", "strong": True},
    "SDV": {"pattern": r"sdv|synthetic data vault|datacebo", "type": "Bibliothèque", "strong": True},
    "Tonic.ai": {"pattern": r"tonic(?:\.ai|[ -]ai)", "type": "Plateforme", "strong": True},
    "Synthcity": {"pattern": r"synthcity", "type": "Bibliothèque", "strong": True},
    "NVIDIA NeMo": {"pattern": r"nemo (?:data designer|safe synthesizer)", "type": "Plateforme", "strong": True},
    "NVIDIA Nemotron": {"pattern": r"nemotron", "type": "Plateforme", "strong": False},
    "Syntho": {"pattern": r"syntho", "type": "Plateforme", "strong": True},
    "CTGAN / TVAE": {"pattern": r"ctgan|tvae|ctab-gan\+?|tablegan", "type": "GAN tabulaire", "strong": True},
    "GAN": {"pattern": r"w?gans?|generative adversarial networks?", "type": "Algorithme", "strong": False},
    "Modèles de diffusion": {"pattern": r"diffusion[ -](?:based )?(?:probabilistic )?models?|tabddpm|tabsyn|latent diffusion|tabular diffusion|flow matching", "type": "Algorithme", "strong": False},
    "LLM": {"pattern": r"llms?|large language models?", "type": "Algorithme", "strong": False},
    "VAE": {"pattern": r"vaes?|variational auto-?encoders?", "type": "Algorithme", "strong": False},
    "Copules": {"pattern": r"copulas?", "type": "Algorithme", "strong": False},
    "SMOTE": {"pattern": r"smote", "type": "Augmentation", "strong": True},
}

METRICS = {
    "Confidentialité différentielle": r"differential(?:ly)? priva(?:cy|te)",
    "Inférence d'appartenance": r"membership[ -]inference",
    "Réidentification": r"re-?identif\w+",
    "Distance au plus proche (DCR)": r"dcr|distance to (?:the )?closest record|nearest[ -]neighbou?r distance",
    "k-anonymat": r"k-anonymity|l-diversity|t-closeness",
    "Entraîner sur synthétique, tester sur réel (TSTR)": r"tstr|train(?:ed|ing)? on synthetic",
    "Fidélité statistique": r"(?:statistical|distributional) (?:fidelity|similarity|accuracy)|fidelity",
    "Distance de Wasserstein": r"wasserstein",
    "Divergence JS / KL": r"jensen-shannon|kullback-leibler|kl[ -]divergence",
    "Test de Kolmogorov-Smirnov": r"kolmogorov-smirnov|ks[ -](?:test|statistic)",
    "FID": r"fid|fr[ée]chet inception",
}

SECTORS = {
    "Santé": r"health\w*|patients?|clinical\w*|medical\w*|medicine|hospitals?|ehrs?|biomedical|disease|cancer|drug",
    "Banque et finance": r"banks?|banking|financ\w+|fraud\w*|credit|payments?|anti-money laundering|trading",
    "Assurance": r"insur\w+|actuar\w+|underwriting",
    "Télécoms": r"telecom\w*|telco|mobile networks?|5g|6g|cellular",
}

# Texte de référence : le profil auquel chaque article est comparé (TF-IDF)
SUBJECT_PROFILE = """
synthetic data generation tabular data synthetic datasets artificial data generator platform
statistical properties of real data fidelity utility privacy anonymization re-identification risk
membership inference differential privacy synthetic patients health records banking insurance telecom
data augmentation training data class imbalance oversampling generative adversarial network GAN CTGAN
diffusion model for tabular structured data variational autoencoder large language model generated data
synthetic data quality evaluation benchmark synthetic time series relational database test data
"""

# Notes de 0 à 5 selon les quatre critères du cours (chapitre 2) :
# (autorité, dernière mise à jour, objectivité, organisation de l'information)
_ARXIV = {"type": "arXiv", "scores": (4, 5, 4, 5), "formal": True, "hours": 6}
_GOOGLE = "https://news.google.com/rss/search?q=%22synthetic+data%22+"
_LOCALE = "&hl=en-US&gl=US&ceid=US:en"

# "hours" : délai entre deux lectures automatiques. "was" : anciennes adresses de la source.
SOURCES = [
    {**_ARXIV, "name": "arXiv : données tabulaires synthétiques",
     "url": '(abs:"synthetic data" OR abs:"synthetic tabular") AND abs:tabular'},
    {**_ARXIV, "name": "arXiv : confidentialité des données synthétiques",
     "url": 'abs:"synthetic data" AND (abs:privacy OR abs:"membership inference" OR abs:"re-identification")'},
    {**_ARXIV, "name": "arXiv : secteurs régulés",
     "url": '(ti:synthetic OR abs:"synthetic data generation" OR abs:"synthetic tabular" OR abs:"synthetic health data" '
            'OR abs:"synthetic patient") AND abs:"synthetic data" AND (abs:healthcare OR abs:"health records" '
            'OR abs:clinical OR abs:banking OR abs:financial OR abs:insurance OR abs:telecom OR abs:fraud)',
     "was": ['abs:"synthetic data" AND (abs:healthcare OR abs:patient OR abs:banking OR abs:insurance OR abs:telecom OR abs:fraud)']},
    {**_ARXIV, "name": "arXiv : data augmentation",
     "url": 'ti:"data augmentation" OR (abs:"data augmentation" AND abs:tabular)'},
    {**_ARXIV, "name": "arXiv : télécoms",
     "url": '(ti:"synthetic data" OR ti:"synthetic network" OR ti:"synthetic traffic" OR ti:"traffic generation" '
            'OR ti:"data augmentation" OR ti:"data generation") AND (abs:telecom OR abs:telecommunications OR abs:5G '
            'OR abs:6G OR abs:wireless OR abs:"mobile network" OR abs:"network traffic")'},
    {"name": "Crossref : synthetic tabular data", "type": "Crossref", "scores": (4, 5, 4, 4), "formal": True,
     "hours": 24, "url": "synthetic tabular data generation", "was": ["synthetic tabular data generation privacy"]},
    {"name": "OpenAlex : revues et conférences", "type": "OpenAlex", "scores": (4, 5, 4, 5), "formal": True,
     "hours": 24, "url": '"synthetic tabular data"'},
    {"name": "Europe PMC : santé", "type": "EuropePMC", "scores": (5, 5, 5, 5), "formal": True, "hours": 24,
     "url": 'TITLE:"synthetic data" AND (TITLE_ABS:health OR TITLE_ABS:patient OR TITLE_ABS:clinical)'},
    {"name": "Office européen des brevets", "type": "EPO", "scores": (5, 5, 4, 4), "formal": True, "hours": 168,
     "url": "synthetic ([a-z]+ )?(data|dataset|population)|synthetic generation of data|data augmentation|"
            "artificial data|dataset anonymi"},
    {"name": "Institut canadien des actuaires", "type": "RSS", "scores": (4, 3, 4, 3), "formal": True, "hours": 24,
     "url": "https://www.cia-ica.ca/?s=%22synthetic+data%22&feed=rss2"},
    {"name": "FCA, régulateur financier britannique", "type": "Sitemap", "scores": (5, 4, 4, 3), "formal": True,
     "hours": 168, "url": "https://www.fca.org.uk/sitemap-main.xml#synthetic-data"},
    {"name": "GitHub : SDV", "type": "GitHub", "scores": (5, 5, 3, 4), "formal": True, "hours": 1,
     "url": "sdv-dev/SDV", "was": ["https://github.com/sdv-dev/SDV/releases.atom"]},
    {"name": "GitHub : MOSTLY AI", "type": "GitHub", "scores": (4, 5, 3, 3), "formal": True, "hours": 1,
     "url": "mostly-ai/mostlyai", "was": ["https://github.com/mostly-ai/mostlyai/releases.atom"]},
    {"name": "GitHub : YData Synthetic", "type": "GitHub", "scores": (3, 2, 3, 3), "formal": True, "hours": 24,
     "url": "Data-Centric-AI-Community/fg-data-synthetic",
     "was": ["https://github.com/ydataai/ydata-synthetic/releases.atom"],
     "note": "Technologie rachetée par KPMG (annonce d'octobre 2025). Dernière version publiée en avril 2026. "
             "Source conservée car elle est citée dans le sujet."},
    {"name": "GitHub : NeMo Data Designer", "type": "GitHub", "scores": (5, 5, 3, 4), "formal": True, "hours": 1,
     "url": "NVIDIA-NeMo/DataDesigner"},
    {"name": "GitHub : NeMo Safe Synthesizer", "type": "GitHub", "scores": (5, 5, 3, 4), "formal": True, "hours": 1,
     "url": "NVIDIA-NeMo/Safe-Synthesizer"},
    {"name": "Blog DataCebo (SDV)", "type": "Website", "scores": (4, 5, 2, 3), "formal": False, "hours": 24,
     "url": "https://datacebo.com/blog/"},
    {"name": "Blog NVIDIA : données synthétiques", "type": "RSS", "scores": (5, 4, 2, 5), "formal": False, "hours": 1,
     "url": "https://developer.nvidia.com/blog/tag/synthetic-data/feed/"},
    {"name": "Blog Syntho", "type": "RSS", "scores": (3, 5, 1, 4), "formal": False, "hours": 1,
     "url": "https://www.syntho.ai/feed/",
     "note": "Syntho a racheté la marque MOSTLY AI en juin 2026."},
    {"name": "Google News : données synthétiques", "type": "RSS", "scores": (3, 5, 3, 2), "formal": False, "hours": 1,
     "url": "https://news.google.com/rss/search?q=intitle:%22synthetic+data%22+when:1y" + _LOCALE},
    {"name": "Hacker News", "type": "HackerNews", "scores": (2, 4, 3, 4), "formal": False, "hours": 1,
     "url": '"synthetic data"'},
    {"name": "dev.to : syntheticdata", "type": "RSS", "scores": (2, 4, 2, 4), "formal": False, "hours": 1,
     "url": "https://dev.to/feed/tag/syntheticdata"},
    {"name": "Medium : synthetic-data", "type": "RSS", "scores": (2, 5, 2, 3), "formal": False, "hours": 1,
     "url": "https://medium.com/feed/tag/synthetic-data"},
]

# Sources étudiées puis arrêtées : leurs articles restent consultables.
RETIRED = [
    {"name": "GitHub : Gretel Synthetics", "scores": (3, 0, 3, 3), "formal": True,
     "url": "https://github.com/gretelai/gretel-synthetics/releases.atom",
     "note": "Le site de Gretel renvoie désormais vers NVIDIA et son projet GitHub est archivé depuis février 2026. "
             "Le suivi continue avec les outils NVIDIA NeMo."},
    {"name": "Blog MOSTLY AI", "scores": (3, 1, 2, 3), "formal": False, "url": "https://mostly.ai/blog",
     "note": "Aucun article depuis décembre 2025."},
    {"name": "Blog Tonic.ai", "scores": (3, 4, 1, 3), "formal": False, "url": "https://www.tonic.ai/blog",
     "note": "Le blog parle surtout d'autres sujets : 2 articles sur 10 concernaient la veille."},
    *({"name": f"Google News : {label}", "scores": scores, "formal": False,
       "url": f"{_GOOGLE}({terms}){_LOCALE}", "note": "Remplacée par une seule recherche, plus précise."}
      for label, scores, terms in [
          ("plateformes", (3, 5, 3, 2), "Gretel+OR+%22MOSTLY+AI%22+OR+YData+OR+Tonic.ai+OR+NVIDIA"),
          ("banque et assurance", (3, 3, 3, 2), "bank+OR+insurance+OR+fraud"),
          ("santé", (3, 5, 3, 2), "healthcare+OR+patient+OR+clinical"),
          ("télécoms", (3, 5, 3, 1), "telecom+OR+5G+OR+operator")]),
]
