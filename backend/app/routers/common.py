from typing import Annotated

from fastapi import Depends, Path, Query

RecordId = Annotated[int, Path(gt=0, le=2147483647)]


def pagination(page: Annotated[int, Query(ge=1, le=2147483647)] = 1,
               size: Annotated[int, Query(ge=1, le=100)] = 20) -> tuple[int, int]:
    return page, size


Pagination = Annotated[tuple[int, int], Depends(pagination)]
