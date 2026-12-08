import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import get_current_user
from app.database.session import get_db
from app.models.models import Analysis, Comparison, Event, Feedback, Phase, Report, Upload, User
from app.schemas.schemas import ReportCreateRequest
from app.services.reports.pdf_generator import generate_analysis_pdf, generate_comparison_pdf

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.post("/{analysis_id}/generate", status_code=status.HTTP_201_CREATED)
def generate_report_for_analysis(
    analysis_id: str,
    payload: ReportCreateRequest = ReportCreateRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    analysis = (
        db.query(Analysis)
        .filter(Analysis.analysis_id == analysis_id, Analysis.user_id == current_user.user_id)
        .first()
    )
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis not found.")

    upload = db.query(Upload).filter(Upload.upload_id == analysis.upload_id).first()
    event = db.query(Event).filter(Event.event_id == upload.event_id).first() if upload else None
    phase = db.query(Phase).filter(Phase.phase_id == upload.phase_id).first() if upload and upload.phase_id else None
    feedback_samples = (
        db.query(Feedback)
        .filter(Feedback.upload_id == analysis.upload_id, Feedback.is_valid.is_(True))
        .order_by(Feedback.created_at.asc())
        .limit(250)
        .all()
    )

    user_report_dir = settings.resolved_report_dir / current_user.user_id
    filename = f"zyra_report_{analysis.analysis_id[:8]}_{uuid.uuid4().hex[:6]}.pdf"
    out_path = user_report_dir / filename

    generate_analysis_pdf(
        output_path=out_path,
        event_title=event.title if event else "Workshop Feedback",
        phase_name=phase.phase_name if phase else None,
        upload_filename=upload.filename if upload else "feedback",
        analysis_date=analysis.created_at,
        analysis=analysis,
        sample_feedback=feedback_samples,
        language=payload.language,
    )

    report = Report(
        analysis_id=analysis.analysis_id,
        user_id=current_user.user_id,
        report_type="analysis",
        language=payload.language,
        report_path=str(out_path),
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return {
        "report_id": report.report_id,
        "analysis_id": report.analysis_id,
        "report_type": report.report_type,
        "language": report.language,
        "generated_at": report.generated_at.isoformat(),
    }


@router.post("/comparison/{comparison_id}/generate", status_code=status.HTTP_201_CREATED)
def generate_report_for_comparison(
    comparison_id: str,
    payload: ReportCreateRequest = ReportCreateRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    comp = (
        db.query(Comparison)
        .filter(Comparison.comparison_id == comparison_id, Comparison.user_id == current_user.user_id)
        .first()
    )
    if not comp:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comparison not found.")

    user_report_dir = settings.resolved_report_dir / current_user.user_id
    filename = f"zyra_comparison_{comp.comparison_id[:8]}_{uuid.uuid4().hex[:6]}.pdf"
    out_path = user_report_dir / filename
    generate_comparison_pdf(out_path, comp, language=payload.language)

    report = Report(
        comparison_id=comp.comparison_id,
        user_id=current_user.user_id,
        report_type="comparison",
        language=payload.language,
        report_path=str(out_path),
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return {
        "report_id": report.report_id,
        "comparison_id": report.comparison_id,
        "report_type": report.report_type,
        "language": report.language,
        "generated_at": report.generated_at.isoformat(),
    }


@router.get("")
def list_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Report)
        .filter(Report.user_id == current_user.user_id)
        .order_by(Report.generated_at.desc())
        .all()
    )
    return [
        {
            "report_id": r.report_id,
            "analysis_id": r.analysis_id,
            "comparison_id": r.comparison_id,
            "report_type": r.report_type,
            "language": r.language,
            "filename": Path(r.report_path).name,
            "generated_at": r.generated_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/{report_id}/download")
def download_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(Report)
        .filter(Report.report_id == report_id, Report.user_id == current_user.user_id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    path = Path(report.report_path)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="PDF file not found on disk.")
    return FileResponse(path=str(path), media_type="application/pdf", filename=path.name)


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(
    report_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    report = (
        db.query(Report)
        .filter(Report.report_id == report_id, Report.user_id == current_user.user_id)
        .first()
    )
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    Path(report.report_path).unlink(missing_ok=True)
    db.delete(report)
    db.commit()
    return None
