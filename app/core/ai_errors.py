"""Public AI failures contain fixed messages, never upstream response bodies."""

from fastapi import HTTPException

AI_ERRORS = {
    "not_configured": (503, "Máy chủ chưa cấu hình dịch vụ AI. Vui lòng liên hệ quản trị viên."),
    "authentication": (503, "Dịch vụ AI từ chối khóa truy cập hoặc quyền sử dụng model. Quản trị viên cần kiểm tra cấu hình trên server."),
    "model_unavailable": (503, "Model AI đã cấu hình không khả dụng. Quản trị viên cần kiểm tra tên model và quyền truy cập."),
    "rate_limited": (503, "Dịch vụ AI đang hết hạn mức hoặc nhận quá nhiều yêu cầu. Vui lòng thử lại sau."),
    "request_rejected": (502, "Dịch vụ AI không chấp nhận yêu cầu. Quản trị viên cần kiểm tra model, hỗ trợ ảnh và định dạng JSON."),
    "timeout": (504, "Dịch vụ AI phản hồi quá lâu. Vui lòng thử lại sau."),
    "connection": (502, "Máy chủ chưa kết nối được dịch vụ AI. Vui lòng thử lại sau."),
    "provider_unavailable": (502, "Dịch vụ AI đang gặp sự cố. Vui lòng thử lại sau."),
    "empty_response": (502, "AI chưa trả về kết quả có thể sử dụng. Vui lòng thử lại."),
    "truncated_response": (502, "Câu trả lời AI bị ngắt trước khi hoàn tất. Hãy thử câu hỏi ngắn hơn hoặc ảnh ít món hơn."),
    "invalid_response": (502, "AI trả về dữ liệu chưa đúng định dạng. Vui lòng thử lại."),
}


class AIProviderError(HTTPException):
    def __init__(self, kind: str):
        self.kind = kind
        status_code, detail = AI_ERRORS[kind]
        super().__init__(status_code=status_code, detail=detail)


def stored_ai_error(response: dict | None) -> str | None:
    """Only allow known codes out of stored JSON, including legacy/error rows."""
    kind = (response or {}).get("error_kind")
    return AI_ERRORS[kind][1] if isinstance(kind, str) and kind in AI_ERRORS else None
