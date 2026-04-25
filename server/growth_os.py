import os
from server.db import SessionLocal, Action, ProjectSettings, SuccessLog
from server.executor import dispatch_action

def run_autopilot_cycle(job_id: int):
    """The 'Brain Controller' that decides which actions to run automatically."""
    db = SessionLocal()
    try:
        settings = db.query(ProjectSettings).filter(ProjectSettings.job_id == job_id).first()
        if not settings or not settings.autopilot_enabled:
            return "Autopilot disabled"
            
        # 1. Fetch pending actions
        pending = db.query(Action).filter(Action.job_id == job_id, Action.status == 'pending').all()
        if not pending: return "No pending actions found"
        
        # 2. Rank based on Global Priority (ROI * Score)
        # We also consult SuccessLog to 'Scale' what works
        ranked = []
        for act in pending:
            s_log = db.query(SuccessLog).filter(SuccessLog.action_type == act.type).first()
            log_bonus = s_log.avg_roi if s_log else 10
            
            global_score = act.priority_score * (log_bonus / 10)
            ranked.append((act, global_score))
            
        ranked.sort(key=lambda x: x[1], reverse=True)
        
        # 3. Pick top items based on budget/mix
        top_tasks = ranked[:3] # Simulate picking top 3 daily
        
        executed_count = 0
        for act, score in top_tasks:
            print(f"Autopilot: Dispatching {act.type} task with score {score}")
            # In production: trigger Celery
            dispatch_action.delay(act.id)
            executed_count += 1
            
        return f"Autopilot executed {executed_count} tasks"
    finally:
        db.close()

def log_action_success(action_id: int, roi: int):
    """Updates the Learning Engine with result data."""
    db = SessionLocal()
    try:
        action = db.query(Action).filter(Action.id == action_id).first()
        if not action: return
        
        s_log = db.query(SuccessLog).filter(SuccessLog.action_type == action.type).first()
        if not s_log:
            s_log = SuccessLog(action_type=action.type, avg_roi=roi, success_count=1)
            db.add(s_log)
        else:
            # Simple moving average for learning
            s_log.avg_roi = (s_log.avg_roi + roi) // 2
            s_log.success_count += 1
            
        db.commit()
    finally:
        db.close()

def get_growth_strategy(job_id: int):
    """Generates a high-level 30-day strategy plan."""
    db = SessionLocal()
    try:
        # Pull high ROI entities and historical success
        logs = db.query(SuccessLog).order_by(SuccessLog.avg_roi.desc()).all()
        best_type = logs[0].action_type if logs else "content"
        
        return {
            "strategy": f"Focus on {best_type} as it shows highest ROI.",
            "target_roi": "120%",
            "recommended_actions": 15
        }
    finally:
        db.close()
