import unittest

from app.services.vector_service import search_documents_by_keywords


class KeywordSearchTests(unittest.TestCase):
    def test_query_matches_title_and_content(self):
        documents = [
            {
                "id": 1,
                "title": "MongoDB Atlas Guide",
                "extracted_text": "A practical guide to MongoDB Atlas and cloud deployment.",
                "service": "default",
                "file_path": "doc1.pdf",
            },
            {
                "id": 2,
                "title": "React Overview",
                "extracted_text": "This document explains React components and hooks.",
                "service": "default",
                "file_path": "doc2.pdf",
            },
        ]

        results = search_documents_by_keywords(documents, query="mongo", limit=5)

        self.assertGreaterEqual(len(results), 1)
        self.assertEqual(results[0]["metadata"]["document_id"], 1)


if __name__ == "__main__":
    unittest.main()
