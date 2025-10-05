# utils/vpn_scoring.py
from typing import Dict, List, Any
import threading

class VPNScoreRegistry:
    """
    Holds VPN performance scores for routing decisions.
    Thread-safe.
    """
    def __init__(self):
        self._lock = threading.Lock()
        self._scores: Dict[str, List[float]] = {}  # vpn_id -> list of recent scores

    def record(self, vpn_id: str, score: float):
        with self._lock:
            if vpn_id not in self._scores:
                self._scores[vpn_id] = []
            self._scores[vpn_id].append(score)
            # keep last 100 scores
            if len(self._scores[vpn_id]) > 100:
                self._scores[vpn_id] = self._scores[vpn_id][-100:]

    def best_of(self, candidates: List[str], top_n: int = 3) -> List[str]:
        """
        Return top N vpn_id from candidates by average score.
        """
        avg_scores = {}
        with self._lock:
            for vpn in candidates:
                scores = self._scores.get(vpn, [])
                avg_scores[vpn] = sum(scores) / len(scores) if scores else 0.5  # unknown default 0.5
        sorted_vpns = sorted(avg_scores.items(), key=lambda x: x[1], reverse=True)
        return [vpn for vpn, _ in sorted_vpns[:top_n]]
