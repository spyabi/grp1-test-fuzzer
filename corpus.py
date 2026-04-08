from pathlib import Path


class CorpusManager:
    def __init__(self, seeds_dir: Path):
        self.seeds_dir = Path(seeds_dir)

    def load_seeds(self) -> list[bytes]:
        seeds = []
        if not self.seeds_dir.exists():
            return seeds

        for path in sorted(self.seeds_dir.iterdir()):
            if path.is_file():
                data = path.read_bytes().strip()
                if data:
                    seeds.append(data)
        return seeds

    def add_to_queue(self, queue_dir: Path, data: bytes, idx: int) -> Path:
        queue_dir.mkdir(parents=True, exist_ok=True)
        out = queue_dir / f"id_{idx:06d}"
        out.write_bytes(data)
        return out