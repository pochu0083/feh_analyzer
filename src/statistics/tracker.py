"""Statistics tracking for summoning sessions."""

import json
from pathlib import Path
from typing import Dict, List
from datetime import datetime
import uuid


class SessionTracker:
    """Tracks summoning session statistics."""

    def __init__(self, data_dir: str = "data/sessions"):
        """
        Initialize session tracker.

        Args:
            data_dir: Directory to store session data
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def create_session(self, name: str = None) -> str:
        """
        Create a new summoning session.

        Args:
            name: Optional session name

        Returns:
            Session ID
        """
        session_id = str(uuid.uuid4())

        session_data = {
            'session_id': session_id,
            'name': name or f"Session {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            'created_at': datetime.now().isoformat(),
            'images': [],
            'statistics': {
                'total_summons': 0,
                '5_star': 0,
                '4_star': 0,
                '3_star': 0,
                '5_star_rate': 0.0,
                '4_star_rate': 0.0,
                '3_star_rate': 0.0
            }
        }

        self._save_session(session_id, session_data)
        return session_id

    def add_image_results(
        self,
        session_id: str,
        filename: str,
        results: List[Dict],
        resolution: str,
        validation_passed: bool
    ):
        """
        Add image analysis results to session.

        Args:
            session_id: Session ID
            filename: Image filename
            results: List of hero detection results (as dicts)
            resolution: Image resolution string
            validation_passed: Whether validation passed
        """
        session_data = self._load_session(session_id)

        if session_data is None:
            raise ValueError(f"Session not found: {session_id}")

        # Add image record
        image_record = {
            'filename': filename,
            'resolution': resolution,
            'timestamp': datetime.now().isoformat(),
            'validation_passed': validation_passed,
            'heroes': results
        }

        session_data['images'].append(image_record)

        # Update statistics
        self._update_statistics(session_data)

        # Save
        self._save_session(session_id, session_data)

    def _update_statistics(self, session_data: Dict):
        """Update session statistics based on all images."""
        total_summons = 0
        three_star = 0
        four_star = 0
        five_star = 0

        for image in session_data['images']:
            if not image.get('validation_passed', False):
                continue

            for hero in image['heroes']:
                if hero.get('detected', False):
                    total_summons += 1
                    stars = hero['stars']

                    if stars == 3:
                        three_star += 1
                    elif stars == 4:
                        four_star += 1
                    elif stars == 5:
                        five_star += 1

        # Calculate rates
        if total_summons > 0:
            five_star_rate = five_star / total_summons
            four_star_rate = four_star / total_summons
            three_star_rate = three_star / total_summons
        else:
            five_star_rate = 0.0
            four_star_rate = 0.0
            three_star_rate = 0.0

        session_data['statistics'] = {
            'total_summons': total_summons,
            '5_star': five_star,
            '4_star': four_star,
            '3_star': three_star,
            '5_star_rate': round(five_star_rate, 4),
            '4_star_rate': round(four_star_rate, 4),
            '3_star_rate': round(three_star_rate, 4)
        }

    def get_session(self, session_id: str) -> Dict:
        """Get session data."""
        return self._load_session(session_id)

    def list_sessions(self) -> List[Dict]:
        """List all sessions with basic info."""
        sessions = []

        for session_file in self.data_dir.glob("*.json"):
            try:
                with open(session_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                sessions.append({
                    'session_id': data['session_id'],
                    'name': data['name'],
                    'created_at': data['created_at'],
                    'total_summons': data['statistics']['total_summons'],
                    'five_star_count': data['statistics']['5_star']
                })
            except Exception as e:
                print(f"Error loading session {session_file}: {e}")

        return sorted(sessions, key=lambda x: x['created_at'], reverse=True)

    def _load_session(self, session_id: str) -> Dict:
        """Load session data from file."""
        session_file = self.data_dir / f"{session_id}.json"

        if not session_file.exists():
            return None

        try:
            with open(session_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading session: {e}")
            return None

    def _save_session(self, session_id: str, session_data: Dict):
        """Save session data to file."""
        session_file = self.data_dir / f"{session_id}.json"

        try:
            with open(session_file, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving session: {e}")


def format_statistics(stats: Dict) -> str:
    """Format statistics dictionary as readable string."""
    lines = [
        "Statistics Summary:",
        "=" * 50,
        f"Total Summons: {stats['total_summons']}",
        "",
        "Star Distribution:",
        f"  5★: {stats['5_star']:3d} ({stats['5_star_rate']:6.2%})",
        f"  4★: {stats['4_star']:3d} ({stats['4_star_rate']:6.2%})",
        f"  3★: {stats['3_star']:3d} ({stats['3_star_rate']:6.2%})",
        "",
        f"Expected 5★ rate: 6.00%",
        f"Actual 5★ rate: {stats['5_star_rate']:6.2%}",
    ]

    # Calculate difference from expected
    expected_5star = 0.06
    diff = stats['5_star_rate'] - expected_5star

    if diff > 0:
        lines.append(f"  → {diff:+.2%} above expected (lucky!)")
    elif diff < 0:
        lines.append(f"  → {diff:+.2%} below expected (unlucky)")
    else:
        lines.append(f"  → Exactly expected rate")

    return "\n".join(lines)
