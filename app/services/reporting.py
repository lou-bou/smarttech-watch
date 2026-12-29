"""Bulletins de veille : contenu, PDF et newsletter."""
import os
import smtplib
from collections import Counter
from datetime import datetime, time, timedelta

from flask import current_app, render_template
from fpdf import FPDF

from app import db
from app.models import Article, Report, Theme, User, now
from app.services.analytics import count_field, technology_table
from app.services.mailer import send_mail


def article_date(article):
    return article.published_at or article.collected_at


def build_payload(start, end, theme=None, sector=None):
    """Contenu du bulletin : uniquement des articles validés, publiés dans la période,
    pour toute la veille ou pour un seul thème ou secteur."""
    low, high = datetime.combine(start, time.min), datetime.combine(end, time.max)
    articles = [a for a in Article.query.filter_by(status="validated")
                if low <= article_date(a) <= high
                and (not theme or a.theme_id == theme.id)
                and (not sector or sector in (a.sectors or []))]
    articles.sort(key=lambda a: (-a.relevance, a.id))
    sections = []
    for theme in [*Theme.query.order_by(Theme.id), None]:
        found = [a for a in articles if a.theme_id == (theme.id if theme else None)]
        if found:
            sections.append({
                "theme": theme.name if theme else "Autres informations",
                "description": theme.description if theme else "",
                "articles": [{
                    "id": a.id, "title": a.title, "url": a.url, "source": a.source.name,
                    "date": article_date(a).strftime("%d/%m/%Y"), "summary": a.summary or "",
                    "note": a.analyst_note or "", "technologies": a.technologies or [],
                } for a in found]})
    return {
        "total": len(articles), "sections": sections,
        "technologies": [{"name": t["name"], "type": t["type"], "count": t["count"],
                          "sectors": t["sectors"]}
                         for t in technology_table(articles) if t["count"]],
        "metrics": count_field(articles, "metrics"),
        "sectors": count_field(articles, "sectors"),
    }


def create_report(title, texts, start, end, user, theme=None, sector=None):
    """texts : synthèse, opportunités, menaces et recommandations écrites par le spécialiste."""
    payload = build_payload(start, end, theme, sector)
    if not payload["total"]:
        return None
    report = Report(title=title, **texts, period_start=start, period_end=end,
                    payload=payload, created_by_id=user.id,
                    scope=" · ".join(filter(None, [theme and theme.name, sector])) or None)
    db.session.add(report)
    db.session.commit()
    return report


TEXTS = {
    "introduction": "Synthèse",
    "opportunities": "Opportunités",
    "threats": "Menaces",
    "recommendations": "Recommandations",
}


def report_texts(report):
    """Textes du spécialiste réellement remplis : [(titre, texte)]."""
    return [(label, getattr(report, name)) for name, label in TEXTS.items() if getattr(report, name)]


class _Pdf(FPDF):
    def footer(self):
        self.set_y(-14)
        self.set_font("DejaVu", size=8)
        self.set_text_color(110)
        self.cell(0, 6, f"Veille Données Synthétiques · page {self.page_no()}/{{nb}}", align="C")


def render_pdf(report):
    pdf = _Pdf(format="A4")
    fonts = os.path.join(current_app.static_folder, "fonts")
    pdf.add_font("DejaVu", "", os.path.join(fonts, "DejaVuSans.ttf"))
    pdf.add_font("DejaVu", "B", os.path.join(fonts, "DejaVuSans-Bold.ttf"))
    pdf.set_margins(18, 18)
    pdf.set_auto_page_break(True, margin=20)
    pdf.set_title(report.title)
    pdf.add_page()

    def write(text, size=10, bold=False, color=(35, 40, 50), gap=1.5, link=""):
        pdf.set_font("DejaVu", "B" if bold else "", size)
        pdf.set_text_color(*color)
        pdf.multi_cell(0, size * 0.52, text, align="L", link=link, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(gap)

    payload = report.payload
    write(report.title, 19, True, (16, 42, 90), 2)
    write(f"Période du {report.period_start:%d/%m/%Y} au {report.period_end:%d/%m/%Y}  ·  "
          f"{payload['total']} article(s) validé(s)", 9, color=(95, 100, 110), gap=4)
    if report.scope:
        write(f"Périmètre : {report.scope}", 9, color=(95, 100, 110), gap=4)
    for label, content in report_texts(report):
        write(label, 12, True, (16, 42, 90), 1)
        write(content, 10.5, gap=4)

    for section in payload["sections"]:
        if pdf.get_y() > 245:
            pdf.add_page()
        pdf.ln(2)
        write(f"{section['theme']} ({len(section['articles'])})", 14, True, (16, 42, 90), 1)
        if section["description"]:
            write(section["description"], 8.5, color=(95, 100, 110), gap=3)
        for a in section["articles"]:
            if pdf.get_y() > 250:
                pdf.add_page()
            write(a["title"], 10.5, True, (29, 78, 170), 0.8, link=a["url"])
            write(f"{a['source']}  ·  {a['date']}", 8, color=(95, 100, 110), gap=1)
            write(a["summary"], 9.5, gap=1)
            if a["note"]:
                write(f"Avis de l'analyste : {a['note']}", 9.5, True, gap=1)
            pdf.ln(3)

    if payload["technologies"]:
        if pdf.get_y() > 215:
            pdf.add_page()
        write("Technologies citées", 14, True, (16, 42, 90), 2)
        pdf.set_font("DejaVu", size=9)
        pdf.set_text_color(35, 40, 50)
        with pdf.table(col_widths=(34, 28, 16, 44), text_align=("LEFT", "LEFT", "CENTER", "LEFT"),
                       line_height=6, borders_layout="HORIZONTAL_LINES") as table:
            for row in [("Technologie", "Type", "Articles", "Secteurs"),
                        *[(t["name"], t["type"], str(t["count"]), ", ".join(t["sectors"]) or "aucun")
                          for t in payload["technologies"]]]:
                cells = table.row()
                for value in row:
                    cells.cell(value)
    return bytes(pdf.output())


def send_newsletter(report):
    """Envoie le bulletin à chaque abonné ; retourne le nombre de messages par canal :
    "smtp" (envoyé), "outbox" (écrit sur le disque) et "refused" (adresse refusée)."""
    pdf = render_pdf(report)
    html = render_template("mail_report.html", report=report, texts=report_texts(report))
    text = "\n\n".join([f"{label}\n{content}" for label, content in report_texts(report)] + [
        f"{s['theme']}\n" + "\n".join(f"- {a['title']} : {a['url']}" for a in s["articles"])
        for s in report.payload["sections"]])
    counts = Counter()
    for user in User.query.filter_by(newsletter=True, is_active=True):
        try:
            counts[send_mail(user.email, report.title, text, html, [(f"bulletin-{report.id}.pdf", pdf)])] += 1
        except smtplib.SMTPRecipientsRefused:  # une mauvaise adresse ne bloque pas les autres abonnés
            counts["refused"] += 1
    sent = counts["smtp" if current_app.config["SMTP_HOST"] else "outbox"]
    if sent:
        report.sent_at, report.sent_to = now(), sent
        db.session.commit()
    return counts


def default_period(days=90):
    today = datetime.now().date()
    return today - timedelta(days=days), today
