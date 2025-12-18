# /// script
# requires-python = "==3.11.*"
# dependencies = [
#   "codewords-client==0.4.0",
#   "fastapi==0.116.1",
#   "openai==1.99.7"
# ]
# [tool.env-checker]
# env_vars = [
#   "PORT=8000",
#   "LOGLEVEL=INFO",
#   "CODEWORDS_API_KEY",
#   "CODEWORDS_RUNTIME_URI"
# ]
# ///

from typing import Literal
from urllib.parse import urljoin
import os

from codewords_client import logger, run_service
from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator
from openai import AsyncOpenAI


# Base de données des métiers tunisiens par profil RIASEC
METIERS_TUNISIE = {
    "R": [
        {"nom_fr": "Mécanicien automobile", "nom_ar": "ميكانيكي سيارات", "secteur": "Automobile", "niveau": "CAP/BTP"},
        {"nom_fr": "Électricien bâtiment", "nom_ar": "كهربائي بناء", "secteur": "BTP", "niveau": "CAP"},
        {"nom_fr": "Plombier", "nom_ar": "سباك", "secteur": "BTP", "niveau": "CAP"},
        {"nom_fr": "Technicien agricole", "nom_ar": "تقني فلاحي", "secteur": "Agriculture", "niveau": "BTS"},
        {"nom_fr": "Soudeur", "nom_ar": "لحام", "secteur": "Industrie", "niveau": "CAP"},
        {"nom_fr": "Menuisier", "nom_ar": "نجار", "secteur": "Artisanat", "niveau": "CAP"},
        {"nom_fr": "Technicien maintenance industrielle", "nom_ar": "تقني صيانة صناعية", "secteur": "Industrie", "niveau": "BTS"},
        {"nom_fr": "Conducteur d'engins", "nom_ar": "سائق آليات ثقيلة", "secteur": "BTP", "niveau": "CAP"},
    ],
    "I": [
        {"nom_fr": "Ingénieur informatique", "nom_ar": "مهندس معلوماتية", "secteur": "Technologie", "niveau": "Licence/Master"},
        {"nom_fr": "Développeur web", "nom_ar": "مطور مواقع", "secteur": "Technologie", "niveau": "BTS/Licence"},
        {"nom_fr": "Technicien de laboratoire", "nom_ar": "تقني مخبر", "secteur": "Santé", "niveau": "BTS"},
        {"nom_fr": "Analyste de données", "nom_ar": "محلل بيانات", "secteur": "Technologie", "niveau": "Licence"},
        {"nom_fr": "Chercheur scientifique", "nom_ar": "باحث علمي", "secteur": "Recherche", "niveau": "Master/Doctorat"},
        {"nom_fr": "Architecte", "nom_ar": "مهندس معماري", "secteur": "BTP", "niveau": "Licence"},
        {"nom_fr": "Pharmacien", "nom_ar": "صيدلي", "secteur": "Santé", "niveau": "Licence"},
    ],
    "A": [
        {"nom_fr": "Designer graphique", "nom_ar": "مصمم جرافيك", "secteur": "Communication", "niveau": "BTS/Licence"},
        {"nom_fr": "Photographe", "nom_ar": "مصور فوتوغرافي", "secteur": "Médias", "niveau": "Formation privée"},
        {"nom_fr": "Styliste mode", "nom_ar": "مصمم أزياء", "secteur": "Mode", "niveau": "BTS"},
        {"nom_fr": "Monteur vidéo", "nom_ar": "مونتير فيديو", "secteur": "Médias", "niveau": "BTS"},
        {"nom_fr": "Architecte d'intérieur", "nom_ar": "مهندس ديكور", "secteur": "Design", "niveau": "Licence"},
        {"nom_fr": "Web designer", "nom_ar": "مصمم مواقع", "secteur": "Technologie", "niveau": "BTS"},
        {"nom_fr": "Artisan potier", "nom_ar": "حرفي فخار", "secteur": "Artisanat", "niveau": "CAP"},
    ],
    "S": [
        {"nom_fr": "Infirmier", "nom_ar": "ممرض", "secteur": "Santé", "niveau": "BTS"},
        {"nom_fr": "Enseignant", "nom_ar": "أستاذ", "secteur": "Éducation", "niveau": "Licence"},
        {"nom_fr": "Assistant social", "nom_ar": "مساعد اجتماعي", "secteur": "Social", "niveau": "Licence"},
        {"nom_fr": "Éducateur spécialisé", "nom_ar": "مربي متخصص", "secteur": "Social", "niveau": "BTS"},
        {"nom_fr": "Psychologue", "nom_ar": "أخصائي نفسي", "secteur": "Santé", "niveau": "Master"},
        {"nom_fr": "Conseiller d'orientation", "nom_ar": "مستشار توجيه", "secteur": "Éducation", "niveau": "Licence"},
        {"nom_fr": "Animateur socioculturel", "nom_ar": "منشط ثقافي واجتماعي", "secteur": "Social", "niveau": "BTS"},
    ],
    "E": [
        {"nom_fr": "Chef d'entreprise", "nom_ar": "رئيس مؤسسة", "secteur": "Entrepreneuriat", "niveau": "Licence"},
        {"nom_fr": "Commercial", "nom_ar": "تاجر", "secteur": "Vente", "niveau": "BTS"},
        {"nom_fr": "Chef de projet", "nom_ar": "مدير مشروع", "secteur": "Management", "niveau": "Licence"},
        {"nom_fr": "Responsable marketing", "nom_ar": "مسؤول تسويق", "secteur": "Marketing", "niveau": "Licence"},
        {"nom_fr": "Agent immobilier", "nom_ar": "وكيل عقاري", "secteur": "Immobilier", "niveau": "BTS"},
        {"nom_fr": "Chargé de clientèle", "nom_ar": "مكلف بالزبائن", "secteur": "Banque/Assurance", "niveau": "BTS"},
        {"nom_fr": "Responsable des ventes", "nom_ar": "مسؤول مبيعات", "secteur": "Commerce", "niveau": "BTS/Licence"},
    ],
    "C": [
        {"nom_fr": "Comptable", "nom_ar": "محاسب", "secteur": "Finance", "niveau": "BTS/Licence"},
        {"nom_fr": "Secrétaire", "nom_ar": "سكرتير", "secteur": "Administration", "niveau": "BTS"},
        {"nom_fr": "Assistant administratif", "nom_ar": "مساعد إداري", "secteur": "Administration", "niveau": "BTS"},
        {"nom_fr": "Gestionnaire de stock", "nom_ar": "مدير مخزون", "secteur": "Logistique", "niveau": "BTS"},
        {"nom_fr": "Contrôleur de gestion", "nom_ar": "مراقب تسيير", "secteur": "Finance", "niveau": "Licence"},
        {"nom_fr": "Agent administratif", "nom_ar": "عون إداري", "secteur": "Administration", "niveau": "BTP"},
        {"nom_fr": "Archiviste", "nom_ar": "أمين أرشيف", "secteur": "Administration", "niveau": "BTS"},
    ]
}

# Base de données des formations tunisiennes
FORMATIONS_TUNISIE = {
    "R": [
        {"nom_fr": "CAP Mécanique auto", "nom_ar": "شهادة كفاءة مهنية في ميكانيك السيارات", "duree": "2 ans", "niveau_requis": "9ème année"},
        {"nom_fr": "CAP Électricité bâtiment", "nom_ar": "شهادة كفاءة مهنية في كهرباء البناء", "duree": "2 ans", "niveau_requis": "9ème année"},
        {"nom_fr": "BTP Maintenance industrielle", "nom_ar": "شهادة تقني مهني في الصيانة الصناعية", "duree": "2 ans", "niveau_requis": "Bac"},
        {"nom_fr": "CAP Soudure", "nom_ar": "شهادة كفاءة مهنية في اللحام", "duree": "2 ans", "niveau_requis": "9ème année"},
        {"nom_fr": "BTS Génie mécanique", "nom_ar": "شهادة تقني سامي في الهندسة الميكانيكية", "duree": "2 ans", "niveau_requis": "Bac"},
    ],
    "I": [
        {"nom_fr": "Licence Informatique", "nom_ar": "إجازة في المعلوماتية", "duree": "3 ans", "niveau_requis": "Bac"},
        {"nom_fr": "BTS Développement web", "nom_ar": "تقني سامي في تطوير المواقع", "duree": "2 ans", "niveau_requis": "Bac"},
        {"nom_fr": "Licence Sciences", "nom_ar": "إجازة في العلوم", "duree": "3 ans", "niveau_requis": "Bac"},
        {"nom_fr": "BTS Analyses biologiques", "nom_ar": "تقني سامي في التحاليل البيولوجية", "duree": "2 ans", "niveau_requis": "Bac"},
        {"nom_fr": "Master Recherche", "nom_ar": "ماجستير بحث", "duree": "2 ans", "niveau_requis": "Licence"},
    ],
    "A": [
        {"nom_fr": "BTS Design graphique", "nom_ar": "تقني سامي في التصميم الجرافيكي", "duree": "2 ans", "niveau_requis": "Bac"},
        {"nom_fr": "Licence Arts", "nom_ar": "إجازة في الفنون", "duree": "3 ans", "niveau_requis": "Bac"},
        {"nom_fr": "BTS Audiovisuel", "nom_ar": "تقني سامي في السمعي البصري", "duree": "2 ans", "niveau_requis": "Bac"},
        {"nom_fr": "Formation Mode & Stylisme", "nom_ar": "تكوين في الموضة والتصميم", "duree": "2-3 ans", "niveau_requis": "Bac"},
        {"nom_fr": "Licence Architecture", "nom_ar": "إجازة في الهندسة المعمارية", "duree": "5 ans", "niveau_requis": "Bac"},
    ],
    "S": [
        {"nom_fr": "BTS Soins infirmiers", "nom_ar": "تقني سامي في العناية التمريضية", "duree": "3 ans", "niveau_requis": "Bac"},
        {"nom_fr": "Licence Éducation", "nom_ar": "إجازة في التربية", "duree": "3 ans", "niveau_requis": "Bac"},
        {"nom_fr": "Licence Psychologie", "nom_ar": "إجازة في علم النفس", "duree": "3 ans", "niveau_requis": "Bac"},
        {"nom_fr": "BTS Travail social", "nom_ar": "تقني سامي في العمل الاجتماعي", "duree": "2 ans", "niveau_requis": "Bac"},
        {"nom_fr": "Formation Éducateur spécialisé", "nom_ar": "تكوين مربي متخصص", "duree": "3 ans", "niveau_requis": "Bac"},
    ],
    "E": [
        {"nom_fr": "BTS Commerce", "nom_ar": "تقني سامي في التجارة", "duree": "2 ans", "niveau_requis": "Bac"},
        {"nom_fr": "Licence Gestion", "nom_ar": "إجازة في التصرف", "duree": "3 ans", "niveau_requis": "Bac"},
        {"nom_fr": "BTS Marketing", "nom_ar": "تقني سامي في التسويق", "duree": "2 ans", "niveau_requis": "Bac"},
        {"nom_fr": "Licence Management", "nom_ar": "إجازة في الإدارة", "duree": "3 ans", "niveau_requis": "Bac"},
        {"nom_fr": "Formation Entrepreneuriat", "nom_ar": "تكوين في ريادة الأعمال", "duree": "1-2 ans", "niveau_requis": "Bac"},
    ],
    "C": [
        {"nom_fr": "BTS Comptabilité", "nom_ar": "تقني سامي في المحاسبة", "duree": "2 ans", "niveau_requis": "Bac"},
        {"nom_fr": "BTS Gestion administrative", "nom_ar": "تقني سامي في التصرف الإداري", "duree": "2 ans", "niveau_requis": "Bac"},
        {"nom_fr": "Licence Finance", "nom_ar": "إجازة في المالية", "duree": "3 ans", "niveau_requis": "Bac"},
        {"nom_fr": "BTP Secrétariat", "nom_ar": "تقني مهني في السكرتارية", "duree": "2 ans", "niveau_requis": "Bac"},
        {"nom_fr": "Formation Assistant de gestion", "nom_ar": "تكوين مساعد تصرف", "duree": "1-2 ans", "niveau_requis": "Bac"},
    ]
}

def calculate_riasec_scores(responses: dict[str, int]) -> dict[str, float]:
    """Calcule les scores RIASEC basés sur les réponses (1-5)"""
    logger.info("STEPLOG START calculate_scores")
    
    # Mappage des questions vers les dimensions
    question_mapping = {
        'r1': 'R', 'r2': 'R', 'r3': 'R', 'r4': 'R', 'r5': 'R',
        'i1': 'I', 'i2': 'I', 'i3': 'I', 'i4': 'I', 'i5': 'I',
        'a1': 'A', 'a2': 'A', 'a3': 'A', 'a4': 'A', 'a5': 'A',
        's1': 'S', 's2': 'S', 's3': 'S', 's4': 'S', 's5': 'S',
        'e1': 'E', 'e2': 'E', 'e3': 'E', 'e4': 'E', 'e5': 'E',
        'c1': 'C', 'c2': 'C', 'c3': 'C', 'c4': 'C', 'c5': 'C'
    }
    
    # Calculer les scores bruts
    raw_scores = {'R': 0, 'I': 0, 'A': 0, 'S': 0, 'E': 0, 'C': 0}
    for question_id, score in responses.items():
        if question_id in question_mapping:
            dimension = question_mapping[question_id]
            raw_scores[dimension] += score
    
    # Normaliser sur 100
    max_possible = 25  # 5 questions * 5 points max
    normalized_scores = {dim: (score / max_possible) * 100 for dim, score in raw_scores.items()}
    
    logger.info("Scores calculated", scores=normalized_scores)
    logger.info("STEPLOG END calculate_scores")
    return normalized_scores

def get_dominant_profiles(scores: dict[str, float], top_n: int = 3) -> list[tuple[str, float]]:
    """Retourne les profils dominants triés par score"""
    sorted_profiles = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    return sorted_profiles[:top_n]

async def generate_career_report(name: str, scores: dict[str, float], language: str) -> str:
    """Génère un rapport d'orientation personnalisé avec IA"""
    logger.info("STEPLOG START generate_report")
    
    dominant_profiles = get_dominant_profiles(scores, top_n=3)
    
    # Préparer les métiers et formations recommandés
    recommended_careers = []
    recommended_formations = []
    
    for profile, score in dominant_profiles:
        if score > 30:  # Seuil de pertinence
            recommended_careers.extend(METIERS_TUNISIE.get(profile, [])[:3])
            recommended_formations.extend(FORMATIONS_TUNISIE.get(profile, [])[:2])
    
    # Générer le rapport avec IA
    client = AsyncOpenAI(base_url=urljoin(os.environ["CODEWORDS_RUNTIME_URI"], "run/gemini/v1"))
    
    profile_names = {"R": "Réaliste/الواقعي", "I": "Investigateur/الباحث", "A": "Artistique/الفني", 
                     "S": "Social/الاجتماعي", "E": "Entreprenant/المبادر", "C": "Conventionnel/التقليدي"}
    
    prompt = f"""Génère un rapport d'orientation professionnelle personnalisé pour {name}.

PROFIL RIASEC:
{chr(10).join([f'- {profile_names[p]}: {s:.1f}%' for p, s in dominant_profiles])}

MÉTIERS RECOMMANDÉS: {len(recommended_careers)}
FORMATIONS RECOMMANDÉES: {len(recommended_formations)}

LANGUE: {'Arabe' if language == 'ar' else 'Français'}

Crée un rapport motivant et encourageant qui:
1. Explique le profil RIASEC de la personne
2. Met en avant ses forces
3. Donne des conseils concrets pour l'orientation
4. Encourage à explorer les métiers et formations

Format: Markdown avec emojis, style jeune et positif, {'en arabe' if language == 'ar' else 'en français'}."""

    response = await client.chat.completions.create(
        model="gemini-2.5-flash",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7
    )
    
    ai_analysis = response.choices[0].message.content
    logger.info("STEPLOG END generate_report")
    return ai_analysis

# -------------------------
# FastAPI Application
# -------------------------
app = FastAPI(
    title="RIASEC Career Advisor - Conseiller d'Orientation RIASEC",
    description="Génère des rapports d'orientation professionnelle bilingues (FR/AR) basés sur le modèle RIASEC pour les jeunes tunisiens.",
    version="1.0.0",
)

class RiasecRequest(BaseModel):
    """Requête avec les réponses aux 30 questions RIASEC"""
    name: str = Field(..., description="Nom de l'étudiant", example="Ahmed Ben Ali", min_length=2, max_length=100)
    language: Literal["fr", "ar"] = Field(
        default="fr",
        description="Langue du rapport (fr=Français, ar=Arabe)",
        json_schema_extra={"enum": ["fr", "ar"]}
    )
    
    # Réponses aux questions Réaliste (1-5)
    r1: int = Field(..., ge=1, le=5, description="J'aime construire des choses de mes mains")
    r2: int = Field(..., ge=1, le=5, description="Je préfère les cours pratiques")
    r3: int = Field(..., ge=1, le=5, description="J'aime réparer des choses")
    r4: int = Field(..., ge=1, le=5, description="Je préfère être dehors et actif")
    r5: int = Field(..., ge=1, le=5, description="Je suis à l'aise avec les outils et machines")
    
    # Réponses aux questions Investigateur (1-5)
    i1: int = Field(..., ge=1, le=5, description="J'adore résoudre des énigmes complexes")
    i2: int = Field(..., ge=1, le=5, description="Je suis curieux et aime comprendre")
    i3: int = Field(..., ge=1, le=5, description="J'aime lire des articles scientifiques")
    i4: int = Field(..., ge=1, le=5, description="J'aime analyser des données")
    i5: int = Field(..., ge=1, le=5, description="Je suis attiré par science/technologie")
    
    # Réponses aux questions Artistique (1-5)
    a1: int = Field(..., ge=1, le=5, description="J'aime exprimer ma créativité")
    a2: int = Field(..., ge=1, le=5, description="Je préfère les environnements flexibles")
    a3: int = Field(..., ge=1, le=5, description="J'apprécie le design et l'esthétique")
    a4: int = Field(..., ge=1, le=5, description="J'aime inventer des histoires")
    a5: int = Field(..., ge=1, le=5, description="J'aime transformer idées en créations")
    
    # Réponses aux questions Social (1-5)
    s1: int = Field(..., ge=1, le=5, description="J'aime aider et conseiller")
    s2: int = Field(..., ge=1, le=5, description="J'aime expliquer et former")
    s3: int = Field(..., ge=1, le=5, description="Je me sens utile en aidant")
    s4: int = Field(..., ge=1, le=5, description="J'aime le travail d'équipe")
    s5: int = Field(..., ge=1, le=5, description="Je suis à l'aise en public")
    
    # Réponses aux questions Entreprenant (1-5)
    e1: int = Field(..., ge=1, le=5, description="J'aime diriger et organiser")
    e2: int = Field(..., ge=1, le=5, description="J'aime les défis et la compétition")
    e3: int = Field(..., ge=1, le=5, description="J'aime convaincre et influencer")
    e4: int = Field(..., ge=1, le=5, description="J'aime prendre des initiatives")
    e5: int = Field(..., ge=1, le=5, description="Je suis à l'aise pour négocier")
    
    # Réponses aux questions Conventionnel (1-5)
    c1: int = Field(..., ge=1, le=5, description="J'aime l'ordre et l'organisation")
    c2: int = Field(..., ge=1, le=5, description="Je suis attentif aux détails")
    c3: int = Field(..., ge=1, le=5, description="J'aime gérer des informations")
    c4: int = Field(..., ge=1, le=5, description="Je suis à l'aise avec les procédures")
    c5: int = Field(..., ge=1, le=5, description="J'aime tenir des registres")

class RiasecResponse(BaseModel):
    """Réponse avec le rapport d'orientation complet"""
    name: str = Field(..., description="Nom de l'étudiant")
    riasec_scores: dict[str, float] = Field(..., description="Scores RIASEC (0-100)")
    dominant_profile: str = Field(..., description="Profil RIASEC dominant")
    top_3_profiles: list[str] = Field(..., description="Top 3 profils RIASEC")
    recommended_careers: list[dict] = Field(..., description="Métiers recommandés")
    recommended_formations: list[dict] = Field(..., description="Formations recommandées")
    career_report_html: str = Field(..., description="Rapport complet en HTML")

@app.get("/")
async def home():
    return {"message": "RIASEC Career Advisor API", "docs": "/docs", "method": "POST /"}

@app.post("/", response_model=RiasecResponse)
async def generate_orientation_report(request: RiasecRequest):
    """
    Génère un rapport d'orientation professionnelle complet basé sur les réponses RIASEC.
    
    Le workflow:
    1. Calcule les scores RIASEC (0-100) pour chaque dimension
    2. Identifie les profils dominants
    3. Recommande des métiers tunisiens adaptés
    4. Recommande des formations disponibles
    5. Génère un rapport HTML bilingue avec conseils personnalisés
    
    **Entrées**: Réponses aux 30 questions (1=Pas du tout d'accord, 5=Tout à fait d'accord)
    **Sortie**: Rapport complet avec profil RIASEC et recommandations
    """
    logger.info("Processing RIASEC assessment", name=request.name, language=request.language)
    logger.info("STEPLOG START riasec_assessment")
    
    # 1. Extraire toutes les réponses
    responses = {
        'r1': request.r1, 'r2': request.r2, 'r3': request.r3, 'r4': request.r4, 'r5': request.r5,
        'i1': request.i1, 'i2': request.i2, 'i3': request.i3, 'i4': request.i4, 'i5': request.i5,
        'a1': request.a1, 'a2': request.a2, 'a3': request.a3, 'a4': request.a4, 'a5': request.a5,
        's1': request.s1, 's2': request.s2, 's3': request.s3, 's4': request.s4, 's5': request.s5,
        'e1': request.e1, 'e2': request.e2, 'e3': request.e3, 'e4': request.e4, 'e5': request.e5,
        'c1': request.c1, 'c2': request.c2, 'c3': request.c3, 'c4': request.c4, 'c5': request.c5
    }
    
    # 2. Calculer les scores RIASEC
    scores = calculate_riasec_scores(responses)
    
    # 3. Identifier les profils dominants
    dominant_profiles = get_dominant_profiles(scores, top_n=3)
    dominant_profile_code = dominant_profiles[0][0]
    top_3_codes = [p[0] for p in dominant_profiles]
    
    # 4. Recommander métiers et formations
    recommended_careers = []
    recommended_formations = []
    
    for profile_code, score in dominant_profiles:
        if score > 30:  # Seuil de pertinence
            recommended_careers.extend(METIERS_TUNISIE.get(profile_code, [])[:3])
            recommended_formations.extend(FORMATIONS_TUNISIE.get(profile_code, [])[:2])
    
    # 5. Générer le rapport HTML
    ai_analysis = await generate_career_report(request.name, scores, request.language)
    
    # 6. Créer le rapport HTML complet
    html_report = create_html_report(
        name=request.name,
        scores=scores,
        dominant_profiles=dominant_profiles,
        careers=recommended_careers,
        formations=recommended_formations,
        ai_analysis=ai_analysis,
        language=request.language
    )
    
    logger.info("STEPLOG END riasec_assessment")
    
    return RiasecResponse(
        name=request.name,
        riasec_scores=scores,
        dominant_profile=dominant_profile_code,
        top_3_profiles=top_3_codes,
        recommended_careers=recommended_careers,
        recommended_formations=recommended_formations,
        career_report_html=html_report
    )

def create_html_report(name: str, scores: dict, dominant_profiles: list, careers: list, 
                        formations: list, ai_analysis: str, language: str) -> str:
    """Crée un rapport HTML bilingue et esthétique"""
    
    profile_names_fr = {"R": "Réaliste", "I": "Investigateur", "A": "Artistique", 
                        "S": "Social", "E": "Entreprenant", "C": "Conventionnel"}
    profile_names_ar = {"R": "الواقعي", "I": "الباحث", "A": "الفني", 
                        "S": "الاجتماعي", "E": "المبادر", "C": "التقليدي"}
    profile_icons = {"R": "🔧", "I": "🔬", "A": "🎨", "S": "🤝", "E": "📈", "C": "📊"}
    
    is_arabic = language == "ar"
    text_dir = "rtl" if is_arabic else "ltr"
    
    title = "تقرير التوجيه المهني" if is_arabic else "Rapport d'Orientation Professionnelle"
    profile_title = "الملف الشخصي RIASEC" if is_arabic else "Profil RIASEC"
    careers_title = "المهن المقترحة" if is_arabic else "Métiers Recommandés"
    formations_title = "التكوينات المقترحة" if is_arabic else "Formations Recommandées"
    
    # Barres de scores
    scores_html = ""
    for profile_code, score in sorted(scores.items(), key=lambda x: x[1], reverse=True):
        profile_name = profile_names_ar[profile_code] if is_arabic else profile_names_fr[profile_code]
        icon = profile_icons[profile_code]
        color = "#4CAF50" if score > 70 else "#2196F3" if score > 50 else "#FF9800"
        scores_html += f"""
        <div style="margin: 15px 0;">
            <div style="display: flex; justify-content: space-between; margin-bottom: 5px; color: white;">
                <span>{icon} {profile_name}</span>
                <span style="font-weight: bold;">{score:.1f}%</span>
            </div>
            <div style="background: #333; border-radius: 10px; overflow: hidden; height: 20px;">
                <div style="background: {color}; width: {score}%; height: 100%; transition: width 0.3s;"></div>
            </div>
        </div>
        """
    
    # Métiers HTML
    careers_html = ""
    for career in careers[:6]:  # Max 6 métiers
        nom = career['nom_ar'] if is_arabic else career['nom_fr']
        careers_html += f"""
        <div style="background: #2a2a2a; padding: 15px; border-radius: 8px; margin: 10px 0; border-left: 4px solid #4CAF50;">
            <h4 style="margin: 0 0 5px 0; color: white;">• {nom}</h4>
            <p style="margin: 0; color: #bbb; font-size: 14px;">{career['secteur']} - {career['niveau']}</p>
        </div>
        """
    
    # Formations HTML
    formations_html = ""
    for formation in formations[:6]:  # Max 6 formations
        nom = formation['nom_ar'] if is_arabic else formation['nom_fr']
        formations_html += f"""
        <div style="background: #2a2a2a; padding: 15px; border-radius: 8px; margin: 10px 0; border-left: 4px solid #2196F3;">
            <h4 style="margin: 0 0 5px 0; color: white;">• {nom}</h4>
            <p style="margin: 0; color: #bbb; font-size: 14px;">{formation['duree']} - {formation['niveau_requis']}</p>
        </div>
        """
    
    return f"""
    <!DOCTYPE html>
    <html dir="{text_dir}">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{title} - {name}</title>
    </head>
    <body style="background: #1a1a1a; color: white; font-family: Arial, sans-serif; padding: 30px; max-width: 900px; margin: 0 auto;">
        
        <div style="text-align: center; margin-bottom: 40px;">
            <h1 style="color: #4CAF50; margin-bottom: 10px;">🎓 {title}</h1>
            <h2 style="color: white; font-weight: normal;">{name}</h2>
        </div>
        
        <div style="background: #252525; padding: 25px; border-radius: 12px; margin-bottom: 30px;">
            <h2 style="color: #4CAF50; margin-top: 0;">📊 {profile_title}</h2>
            {scores_html}
        </div>
        
        <div style="background: #252525; padding: 25px; border-radius: 12px; margin-bottom: 30px;">
            <h2 style="color: #4CAF50; margin-top: 0;">💡 {'التحليل الشخصي' if is_arabic else 'Analyse Personnalisée'}</h2>
            <div style="color: #ddd; line-height: 1.8;">{ai_analysis.replace(chr(10), '<br>')}</div>
        </div>
        
        <div style="background: #252525; padding: 25px; border-radius: 12px; margin-bottom: 30px;">
            <h2 style="color: #4CAF50; margin-top: 0;">🎯 {careers_title}</h2>
            {careers_html}
        </div>
        
        <div style="background: #252525; padding: 25px; border-radius: 12px; margin-bottom: 30px;">
            <h2 style="color: #4CAF50; margin-top: 0;">🎓 {formations_title}</h2>
            {formations_html}
        </div>
        
        <div style="text-align: center; padding: 20px; color: #888; font-size: 14px;">
            <p>{'هذا التقرير مبني على نموذج RIASEC لهولاند للتوجيه المهني' if is_arabic else "Ce rapport est basé sur le modèle RIASEC de Holland pour l'orientation professionnelle"}</p>
        </div>
        
    </body>
    </html>
    """

if __name__ == "__main__":
    run_service(app)
