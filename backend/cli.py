from __future__ import annotations

import json

from .service import AnalyticsPipelineService


def main() -> None:
    result = AnalyticsPipelineService().run()
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
