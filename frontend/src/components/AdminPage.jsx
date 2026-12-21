import React, { useState, useEffect, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  ArrowLeft,
  BookOpen,
  CheckCircle2,
  Cloud,
  CloudOff,
  Edit3,
  Eye,
  FilePlus,
  FileText,
  HelpCircle,
  Lock,
  LogOut,
  Plus,
  RefreshCw,
  Save,
  Search,
  Trash2,
  AlertCircle,
  X,
} from 'lucide-react';
import {
  verifyAdmin,
  getAdminStatus,
  listDocuments,
  getDocument,
  saveDocument,
  deleteDocument,
  listFaqs,
  addFaq,
  updateFaq,
  deleteFaq,
  reindexKnowledgeBase,
} from '../services/adminApi';

const SESSION_KEY = 'epbot_admin_password';
const FAQ_CATEGORIES = [
  'Visa Support',
  'Project Support',
  'Living Costs',
  'Transport',
  'Health & Safety',
  'AIESEC Contacts',
  'General',
];

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  return `${(bytes / 1024).toFixed(1)} KB`;
}

export default function AdminPage({ onBack }) {
  const [password, setPassword] = useState(() => sessionStorage.getItem(SESSION_KEY) || '');
  const [passwordInput, setPasswordInput] = useState('');
  const [isAuthed, setIsAuthed] = useState(false);
  const [authLoading, setAuthLoading] = useState(() => Boolean(sessionStorage.getItem(SESSION_KEY)));
  const [authError, setAuthError] = useState('');

  const [activeTab, setActiveTab] = useState('faqs'); // 'faqs' | 'documents'
  const [status, setStatus] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [faqs, setFaqs] = useState([]);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null); // { type: 'success' | 'warning' | 'error', text: string }

  // Q&A form state
  const [faqSearch, setFaqSearch] = useState('');
  const [editingFaqId, setEditingFaqId] = useState(null);
  const [faqCategory, setFaqCategory] = useState('Project Support');
  const [faqQuestion, setFaqQuestion] = useState('');
  const [faqAnswer, setFaqAnswer] = useState('');

  // Document viewer/editor state
  const [selectedDoc, setSelectedDoc] = useState(null); // filename or '__new__'
  const [docFilename, setDocFilename] = useState('');
  const [docContent, setDocContent] = useState('');
  const [docOriginal, setDocOriginal] = useState('');
  const [docMode, setDocMode] = useState('preview'); // 'preview' | 'edit'
  const [docLoading, setDocLoading] = useState(false);

  const showNotice = (type, text) => setNotice({ type, text });

  const loadAll = useCallback(async (pwd) => {
    const [statusData, docsData, faqsData] = await Promise.all([
      getAdminStatus(pwd),
      listDocuments(pwd),
      listFaqs(pwd),
    ]);
    setStatus(statusData);
    setDocuments(docsData.documents || []);
    setFaqs(faqsData.faqs || []);
    return docsData.documents || [];
  }, []);

  const openDocument = useCallback(async (pwd, filename) => {
    setDocLoading(true);
    setSelectedDoc(filename);
    setDocFilename(filename);
    setDocMode('preview');
    try {
      const data = await getDocument(pwd, filename);
      setDocContent(data.content);
      setDocOriginal(data.content);
    } catch (err) {
      showNotice('error', err.message);
    } finally {
      setDocLoading(false);
    }
  }, []);

  // Auto-verify saved session password on mount
  useEffect(() => {
    const saved = sessionStorage.getItem(SESSION_KEY);
    if (!saved) return;
    let active = true;
    (async () => {
      try {
        await verifyAdmin(saved);
        if (!active) return;
        setPassword(saved);
        setIsAuthed(true);
        const docs = await loadAll(saved);
        if (active && docs.length > 0) {
          openDocument(saved, docs[0].filename);
        }
      } catch {
        if (!active) return;
        sessionStorage.removeItem(SESSION_KEY);
        setPassword('');
        setIsAuthed(false);
      } finally {
        if (active) setAuthLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [loadAll, openDocument]);

  const handleLogin = async (e) => {
    e.preventDefault();
    if (!passwordInput.trim()) return;
    setAuthLoading(true);
    setAuthError('');
    try {
      await verifyAdmin(passwordInput);
      sessionStorage.setItem(SESSION_KEY, passwordInput);
      setPassword(passwordInput);
      setPasswordInput('');
      setIsAuthed(true);
      const docs = await loadAll(passwordInput);
      if (docs.length > 0) {
        openDocument(passwordInput, docs[0].filename);
      }
    } catch (err) {
      setAuthError(err.message);
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    sessionStorage.removeItem(SESSION_KEY);
    setPassword('');
    setIsAuthed(false);
    setNotice(null);
  };

  const reportSyncResult = (actionLabel, result) => {
    const chunks = result.chunks_indexed;
    const syncText = result.github_message ? ` · ${result.github_message}` : '';
    const isWarning = status?.github_configured && !result.github_synced;
    showNotice(
      isWarning ? 'warning' : 'success',
      `${actionLabel} (${chunks} chunks indexed)${syncText}`
    );
  };

  // --- Q&A Handlers -------------------------------------------------------

  const resetFaqForm = () => {
    setEditingFaqId(null);
    setFaqCategory('Project Support');
    setFaqQuestion('');
    setFaqAnswer('');
  };

  const handleStartEditFaq = (faq) => {
    setEditingFaqId(faq.id);
    setFaqCategory(faq.category || 'General');
    setFaqQuestion(faq.question);
    setFaqAnswer(faq.answer);
  };

  const handleSaveFaq = async (e) => {
    e.preventDefault();
    if (!faqQuestion.trim() || !faqAnswer.trim()) return;
    setBusy(true);
    try {
      const payload = {
        question: faqQuestion.trim(),
        answer: faqAnswer.trim(),
        category: faqCategory.trim() || 'General',
      };
      const result = editingFaqId
        ? await updateFaq(password, editingFaqId, payload)
        : await addFaq(password, payload);
      setFaqs(result.faqs || []);
      await loadAll(password);
      if (selectedDoc === 'faqs.md') {
        openDocument(password, 'faqs.md');
      }
      reportSyncResult(editingFaqId ? 'Updated Q&A' : 'Added Q&A', result);
      resetFaqForm();
    } catch (err) {
      showNotice('error', err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteFaq = async (faq) => {
    if (!window.confirm(`Delete this Q&A?\n\n"${faq.question}"`)) return;
    setBusy(true);
    try {
      const result = await deleteFaq(password, faq.id);
      setFaqs(result.faqs || []);
      if (editingFaqId === faq.id) resetFaqForm();
      await loadAll(password);
      reportSyncResult('Deleted Q&A', result);
    } catch (err) {
      showNotice('error', err.message);
    } finally {
      setBusy(false);
    }
  };

  // --- Document Handlers --------------------------------------------------

  const handleNewDocument = () => {
    setSelectedDoc('__new__');
    setDocFilename('');
    const template = '# New Guide Title\n\n## Overview\n\nWrite clear details here so EPBot can answer questions about this topic.\n';
    setDocContent(template);
    setDocOriginal('');
    setDocMode('edit');
  };

  const handleSaveDocument = async () => {
    const target = selectedDoc === '__new__' ? docFilename.trim() : selectedDoc;
    if (!target) {
      showNotice('error', 'Please enter a filename (e.g. project_support.md)');
      return;
    }
    if (!docContent.trim()) {
      showNotice('error', 'Document content cannot be empty.');
      return;
    }
    setBusy(true);
    try {
      const result = await saveDocument(password, target, docContent);
      await loadAll(password);
      setSelectedDoc(result.filename);
      setDocFilename(result.filename);
      setDocOriginal(docContent);
      setDocMode('preview');
      reportSyncResult(`Saved ${result.filename}`, result);
    } catch (err) {
      showNotice('error', err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteDocument = async () => {
    if (!selectedDoc || selectedDoc === '__new__') return;
    if (!window.confirm(`Delete "${selectedDoc}" from the knowledge base? This cannot be undone locally.`)) {
      return;
    }
    setBusy(true);
    try {
      const result = await deleteDocument(password, selectedDoc);
      const docs = await loadAll(password);
      if (docs.length > 0) {
        openDocument(password, docs[0].filename);
      } else {
        setSelectedDoc(null);
        setDocFilename('');
        setDocContent('');
        setDocOriginal('');
      }
      reportSyncResult(`Deleted ${result.filename}`, result);
    } catch (err) {
      showNotice('error', err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleReindex = async () => {
    setBusy(true);
    try {
      const result = await reindexKnowledgeBase(password);
      await loadAll(password);
      showNotice('success', `Re-indexed knowledge base (${result.chunks_indexed} chunks active)`);
    } catch (err) {
      showNotice('error', err.message);
    } finally {
      setBusy(false);
    }
  };

  // --- Login View ---------------------------------------------------------

  if (!isAuthed) {
    return (
      <div className="admin-shell">
        <div className="admin-login-card">
          <div className="admin-login-icon">
            <Lock size={24} />
          </div>
          <h1>EPBot Admin</h1>
          <p className="admin-login-subtitle">
            Manage knowledge base guides, add Q&amp;As, and sync changes to GitHub.
          </p>

          <form onSubmit={handleLogin} className="admin-login-form">
            <input
              type="password"
              className="admin-input"
              placeholder="Enter admin password"
              value={passwordInput}
              onChange={(e) => setPasswordInput(e.target.value)}
              disabled={authLoading}
              autoFocus
            />
            {authError && (
              <div className="admin-alert admin-alert-error">
                <AlertCircle size={16} />
                <span>{authError}</span>
              </div>
            )}
            <button
              type="submit"
              className="admin-btn admin-btn-primary"
              disabled={authLoading || !passwordInput.trim()}
            >
              {authLoading ? 'Signing in...' : 'Unlock Admin Panel'}
            </button>
          </form>

          <button type="button" className="admin-link-btn" onClick={onBack}>
            <ArrowLeft size={15} />
            Back to Chat
          </button>
        </div>
      </div>
    );
  }

  const filteredFaqs = faqs.filter((item) => {
    const q = faqSearch.trim().toLowerCase();
    if (!q) return true;
    return (
      item.question.toLowerCase().includes(q) ||
      item.answer.toLowerCase().includes(q) ||
      (item.category || '').toLowerCase().includes(q)
    );
  });

  const hasUnsavedDoc = docContent !== docOriginal;

  return (
    <div className="admin-shell admin-dashboard">
      <header className="admin-topbar">
        <div className="admin-topbar-left">
          <button type="button" className="admin-btn admin-btn-ghost" onClick={onBack}>
            <ArrowLeft size={16} />
            Back to Chat
          </button>
          <div className="admin-title-group">
            <h1>EPBot Admin</h1>
            {status?.github_configured ? (
              <span className="admin-sync-pill synced" title={`Syncing to ${status.github_repo}@${status.github_branch}`}>
                <Cloud size={13} />
                GitHub Sync: {status.github_repo}
              </span>
            ) : (
              <span
                className="admin-sync-pill local"
                title="Set GITHUB_TOKEN and GITHUB_REPO in .env / Render to sync edits to GitHub"
              >
                <CloudOff size={13} />
                Local Mode (add GITHUB_TOKEN for cloud sync)
              </span>
            )}
          </div>
        </div>

        <div className="admin-topbar-right">
          <button
            type="button"
            className="admin-btn admin-btn-secondary"
            onClick={handleReindex}
            disabled={busy}
          >
            <RefreshCw size={15} className={busy ? 'spin' : ''} />
            Re-index
          </button>
          <button type="button" className="admin-btn admin-btn-ghost" onClick={handleLogout} title="Sign out">
            <LogOut size={16} />
            Sign out
          </button>
        </div>
      </header>

      <div className="admin-stats-bar">
        <div className="admin-stat-card">
          <FileText size={18} />
          <div>
            <span className="admin-stat-value">{status?.documents_count ?? documents.length}</span>
            <span className="admin-stat-label">Documents</span>
          </div>
        </div>
        <div className="admin-stat-card">
          <HelpCircle size={18} />
          <div>
            <span className="admin-stat-value">{status?.faqs_count ?? faqs.length}</span>
            <span className="admin-stat-label">Q&amp;A Pairs</span>
          </div>
        </div>
        <div className="admin-stat-card">
          <BookOpen size={18} />
          <div>
            <span className="admin-stat-value">{status?.chunks_count ?? 0}</span>
            <span className="admin-stat-label">Indexed Chunks</span>
          </div>
        </div>
      </div>

      {notice && (
        <div className={`admin-alert admin-alert-${notice.type}`}>
          {notice.type === 'success' ? <CheckCircle2 size={16} /> : <AlertCircle size={16} />}
          <span>{notice.text}</span>
          <button type="button" className="admin-alert-close" onClick={() => setNotice(null)} aria-label="Dismiss">
            <X size={14} />
          </button>
        </div>
      )}

      <div className="admin-tabs">
        <button
          type="button"
          className={`admin-tab ${activeTab === 'faqs' ? 'active' : ''}`}
          onClick={() => setActiveTab('faqs')}
        >
          <HelpCircle size={16} />
          Questions &amp; Answers ({faqs.length})
        </button>
        <button
          type="button"
          className={`admin-tab ${activeTab === 'documents' ? 'active' : ''}`}
          onClick={() => setActiveTab('documents')}
        >
          <BookOpen size={16} />
          Knowledge Base Docs ({documents.length})
        </button>
      </div>

      {activeTab === 'faqs' ? (
        <div className="admin-faqs-layout">
          <form className="admin-card admin-faq-form" onSubmit={handleSaveFaq}>
            <div className="admin-card-header">
              <h2>{editingFaqId ? 'Edit Question & Answer' : 'Add Question & Answer'}</h2>
              {editingFaqId && (
                <button type="button" className="admin-btn admin-btn-ghost" onClick={resetFaqForm}>
                  Cancel Edit
                </button>
              )}
            </div>

            <div className="admin-field">
              <label htmlFor="faq-category">Category</label>
              <select
                id="faq-category"
                className="admin-input"
                value={FAQ_CATEGORIES.includes(faqCategory) ? faqCategory : 'General'}
                onChange={(e) => setFaqCategory(e.target.value)}
                disabled={busy}
              >
                {FAQ_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div className="admin-field">
              <label htmlFor="faq-question">Question</label>
              <input
                id="faq-question"
                type="text"
                className="admin-input"
                placeholder="e.g. What should I bring for my AIESEC project orientation?"
                value={faqQuestion}
                onChange={(e) => setFaqQuestion(e.target.value)}
                disabled={busy}
                required
              />
            </div>

            <div className="admin-field">
              <label htmlFor="faq-answer">Answer (supports Markdown)</label>
              <textarea
                id="faq-answer"
                className="admin-textarea"
                rows={6}
                placeholder="Write a friendly, clear answer with any helpful steps, links, or contacts..."
                value={faqAnswer}
                onChange={(e) => setFaqAnswer(e.target.value)}
                disabled={busy}
                required
              />
            </div>

            <button
              type="submit"
              className="admin-btn admin-btn-primary"
              disabled={busy || !faqQuestion.trim() || !faqAnswer.trim()}
            >
              {editingFaqId ? <Save size={15} /> : <Plus size={15} />}
              {busy ? 'Saving & Indexing...' : editingFaqId ? 'Update Q&A' : 'Add Q&A to Bot'}
            </button>
          </form>

          <section className="admin-faq-list-pane">
            <div className="admin-search-box">
              <Search size={16} />
              <input
                type="text"
                placeholder="Search Q&As..."
                value={faqSearch}
                onChange={(e) => setFaqSearch(e.target.value)}
              />
            </div>

            {filteredFaqs.length === 0 ? (
              <div className="admin-empty-state">
                <HelpCircle size={28} />
                <p>
                  {faqs.length === 0
                    ? 'No custom Q&As yet. Add your first question and answer on the left — EPBot will learn it right away!'
                    : 'No Q&As match your search.'}
                </p>
              </div>
            ) : (
              <div className="admin-faq-list">
                {filteredFaqs.map((faq) => (
                  <article key={faq.id} className="admin-card admin-faq-item">
                    <div className="admin-faq-item-top">
                      <span className="admin-category-pill">{faq.category}</span>
                      <div className="admin-item-actions">
                        <button
                          type="button"
                          className="admin-icon-action"
                          onClick={() => handleStartEditFaq(faq)}
                          disabled={busy}
                          title="Edit Q&A"
                        >
                          <Edit3 size={15} />
                        </button>
                        <button
                          type="button"
                          className="admin-icon-action danger"
                          onClick={() => handleDeleteFaq(faq)}
                          disabled={busy}
                          title="Delete Q&A"
                        >
                          <Trash2 size={15} />
                        </button>
                      </div>
                    </div>
                    <h3 className="admin-faq-question">{faq.question}</h3>
                    <div className="admin-faq-answer markdown-content">
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>{faq.answer}</ReactMarkdown>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
        </div>
      ) : (
        <div className="admin-docs-layout">
          <aside className="admin-card admin-docs-sidebar">
            <div className="admin-card-header">
              <h2>Curated Guides</h2>
              <button
                type="button"
                className="admin-btn admin-btn-primary admin-btn-sm"
                onClick={handleNewDocument}
                disabled={busy}
              >
                <FilePlus size={14} />
                New
              </button>
            </div>

            <div className="admin-doc-list">
              {documents.map((doc) => (
                <button
                  key={doc.filename}
                  type="button"
                  className={`admin-doc-row ${selectedDoc === doc.filename ? 'active' : ''}`}
                  onClick={() => openDocument(password, doc.filename)}
                >
                  <FileText size={16} />
                  <div className="admin-doc-row-text">
                    <span className="admin-doc-title">{doc.title}</span>
                    <span className="admin-doc-meta">
                      {doc.filename} · {formatBytes(doc.size_bytes)}
                      {doc.is_faq_file ? ' · Managed via Q&As' : ''}
                    </span>
                  </div>
                </button>
              ))}
            </div>
          </aside>

          <section className="admin-card admin-doc-editor">
            {!selectedDoc ? (
              <div className="admin-empty-state">
                <BookOpen size={28} />
                <p>Select a guide on the left or create a new one.</p>
              </div>
            ) : (
              <>
                <div className="admin-editor-toolbar">
                  <div className="admin-editor-title">
                    {selectedDoc === '__new__' ? (
                      <input
                        type="text"
                        className="admin-input admin-filename-input"
                        placeholder="filename.md (e.g. project_support.md)"
                        value={docFilename}
                        onChange={(e) => setDocFilename(e.target.value)}
                        disabled={busy}
                      />
                    ) : (
                      <div className="admin-selected-filename">
                        <FileText size={16} />
                        <span>{selectedDoc}</span>
                        {hasUnsavedDoc && <span className="admin-unsaved-dot">Unsaved</span>}
                      </div>
                    )}
                  </div>

                  <div className="admin-editor-actions">
                    <div className="admin-mode-toggle">
                      <button
                        type="button"
                        className={docMode === 'preview' ? 'active' : ''}
                        onClick={() => setDocMode('preview')}
                      >
                        <Eye size={14} />
                        Preview
                      </button>
                      <button
                        type="button"
                        className={docMode === 'edit' ? 'active' : ''}
                        onClick={() => setDocMode('edit')}
                      >
                        <Edit3 size={14} />
                        Edit
                      </button>
                    </div>

                    <button
                      type="button"
                      className="admin-btn admin-btn-primary admin-btn-sm"
                      onClick={handleSaveDocument}
                      disabled={busy || docLoading || (selectedDoc !== '__new__' && !hasUnsavedDoc)}
                    >
                      <Save size={14} />
                      {busy ? 'Saving...' : 'Save & Index'}
                    </button>

                    {selectedDoc !== '__new__' && (
                      <button
                        type="button"
                        className="admin-btn admin-btn-danger admin-btn-sm"
                        onClick={handleDeleteDocument}
                        disabled={busy || docLoading}
                        title="Delete document"
                      >
                        <Trash2 size={14} />
                      </button>
                    )}
                  </div>
                </div>

                {docLoading ? (
                  <div className="admin-empty-state">Loading document...</div>
                ) : docMode === 'edit' ? (
                  <textarea
                    className="admin-markdown-textarea"
                    value={docContent}
                    onChange={(e) => setDocContent(e.target.value)}
                    disabled={busy}
                    spellCheck="false"
                  />
                ) : (
                  <div className="admin-markdown-preview markdown-content">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>{docContent}</ReactMarkdown>
                  </div>
                )}
              </>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
