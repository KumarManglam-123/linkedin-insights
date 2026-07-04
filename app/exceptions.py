class PageNotFoundError(Exception):
    def __init__(self, page_id: str):
        self.page_id = page_id
        super().__init__(f"Page '{page_id}' could not be found or scraped")


class ScraperError(Exception):
    pass


class PostNotFoundError(Exception):
    def __init__(self, post_id: int):
        self.post_id = post_id
        super().__init__(f"Post '{post_id}' not found")
