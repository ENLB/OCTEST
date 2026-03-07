from datetime import datetime


def run(params: dict, llm, base_path: str):
    request_id = params.get("request_id", "<request_id>")
    objective = params.get("objective", "Approve or deny pending actions quickly from mobile channels")
    prompt = (
        "Create a concise chairman mobile command cheat sheet for approvals and mode controls. "
        f"Objective: {objective}. Include approval command examples for request {request_id}."
    )
    guidance = llm(prompt)
    return {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "request_id_example": request_id,
        "commands": [
            f"APPROVE {request_id} Approved by chairman",
            f"DENY {request_id} Denied by chairman",
            "SET_MODE developer <chairman_phrase>",
            "SET_MODE production",
            "LIST_APPROVALS pending",
            "STATUS",
        ],
        "guidance": guidance,
    }
