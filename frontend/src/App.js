import React, { useEffect, useState } from 'react';
import './App.css';

function App() {
  const [file, setFile] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [documents, setDocuments] = useState([]);
  const [uploadResult, setUploadResult] = useState(null);
  const [searchResult, setSearchResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const fetchDocuments = async () => {
    try {
      const response = await fetch('/api/documents/');
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Unable to load documents');
      setDocuments(data);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const handleUpload = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setUploadResult(null);

    if (!file) {
      setError('Please select a document to upload.');
      setLoading(false);
      return;
    }

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch('/api/documents/upload', {
        method: 'POST',
        body: formData,
      });

      let data = null;
      try {
        data = await response.json();
      } catch {
        data = { detail: await response.text() };
      }

      if (!response.ok) throw new Error(data?.detail || 'Upload failed');
      setUploadResult(data);
      setFile(null);
      await fetchDocuments();
    } catch (err) {
      setError(err.message || 'Upload failed');
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setSearchResult(null);

    try {
      const response = await fetch(`/api/documents/search-vector?query=${encodeURIComponent(searchQuery)}&limit=5`);
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Search failed');
      setSearchResult(data);
    } catch (err) {
      setError(err.message || 'Search failed');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (documentId) => {
    try {
      const response = await fetch(`/api/documents/${documentId}`, { method: 'DELETE' });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || 'Delete failed');
      await fetchDocuments();
    } catch (err) {
      setError(err.message || 'Delete failed');
    }
  };

  return (
    <div className="container">
      <div className="card">
        <h1>GED Aéroport</h1>
        <p>Upload documents, extract text, vectorize them and search semantically from your local backend.</p>
      </div>

      {error && <div className="card" style={{ borderLeft: '4px solid #dc2626', color: '#dc2626' }}>{error}</div>}

      <div className="grid">
        <div className="card">
          <h2>Upload document</h2>
          <form onSubmit={handleUpload}>
            <input type="file" onChange={(e) => setFile(e.target.files[0])} required />
            <button type="submit" disabled={loading}>{loading ? 'Uploading...' : 'Upload'}</button>
          </form>

          {uploadResult && (
            <div style={{ marginTop: 16, background: '#f8fbff', padding: 12, borderRadius: 8 }}>
              <h3>Upload result</h3>
              <pre>{JSON.stringify(uploadResult, null, 2)}</pre>
            </div>
          )}
        </div>

        <div className="card">
          <h2>Semantic search</h2>
          <form onSubmit={handleSearch}>
            <input placeholder="Search query" value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)} required />
            <button type="submit" disabled={loading}>{loading ? 'Searching...' : 'Search'}</button>
          </form>

          {searchResult && (
            <div style={{ marginTop: 16 }}>
              <h3>Search results</h3>
              {searchResult.results && searchResult.results.length > 0 ? (
                searchResult.results.map((result, index) => (
                  <div key={`${result.metadata?.document_id || index}-${index}`} className="result-card">
                    <div className="result-header">
                      <strong>{result.metadata?.title || 'Untitled document'}</strong>
                      <span className="result-badge">Score {result.score}</span>
                    </div>
                    <div className="result-meta">
                      <span>Document ID: {result.metadata?.document_id || '—'}</span>
                      <span>Mot: {result.matched_term || '—'}</span>
                      <span>Distance: {result.distance}</span>
                    </div>
                    <p className="result-excerpt">{result.excerpt || 'No excerpt available.'}</p>
                    <div className="result-file">{result.metadata?.file_path || 'No file path'}</div>
                  </div>
                ))
              ) : (
                <p>No results found.</p>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="card">
        <h2>Uploaded documents</h2>
        {documents.length === 0 ? (
          <p>No documents uploaded yet.</p>
        ) : (
          documents.map((doc) => (
            <div key={doc.id} className="list-item">
              <div>
                <strong>{doc.title}</strong>
                <div style={{ marginTop: 6 }}>
                  <span className="tag">{doc.service || 'No service'}</span>
                  <span className="tag">OCR: {doc.ocr_status || 'pending'}</span>
                </div>
                <div style={{ marginTop: 6, fontSize: 13, color: '#556' }}>
                  {doc.file_path}
                </div>
              </div>
              <button className="secondary" onClick={() => handleDelete(doc.id)}>Delete</button>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export default App;
