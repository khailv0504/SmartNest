"""Trạng thái ba thiết bị mô phỏng, hoàn toàn độc lập với thời tiết."""
NAMES = {"light": "Đèn trần", "fan": "Quạt", "ac": "Máy lạnh"}
POWER = {"light": 12, "fan": 55, "ac": 900}  # W, công suất minh họa


class Room:
    def __init__(self):
        self.state = {"light": True, "fan": True, "ac": False}

    @property
    def watts(self):
        return sum(POWER[key] for key, on in self.state.items() if on)
