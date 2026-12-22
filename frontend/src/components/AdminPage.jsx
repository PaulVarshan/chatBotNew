import React, { useState, useEffect, useCallback, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  AlertCircle,
  ArrowLeft,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  Cloud,
  CloudOff,
  Database,
  Edit3,
  Eye,
  FilePlus,
  FileText,
  HelpCircle,
  Layers,
  Lock,
  LogOut,
  Plus,
  RefreshCw,
  Save,
  Search,
  Trash2,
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
const NEW_DOC = '__new__';
const DESKTOP_QUERY = '(min-width: 960px)';

const proseComponents = {
  a: ({ node: _node, ...props }) => <a {...props} target="_blank" rel="noopener noreferrer" />,
  table: ({ node: _node, ...props }) => (
    <div className="admin-table-scroll">
      <table {...props} />
    </div>
  ),
};

function Prose({ children }) {
  return (
    <div className="admin-prose">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={proseComponents}>
        {children}
      </ReactMarkdown>
    </div>
  );
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  return `${(bytes / 1024).toFixed(1)} KB`;
}

function StorageBadge({ status }) {
  if (status?.supabase_configured) {
    return (
      <span className="admin-badge admin-badge-ok" title="Changes are saved to Supabase">
        <Database size={12} />
        Supabase
      </span>
    );
  }
  if (status?.github_configured) {
    return (
      <span className="admin-badge admin-badge-ok" title={`Syncing to ${status.github_repo}@${status.github_branch}`}>
        <Cloud size={12} />
        GitHub
      </span>
    );
  }
  return (
    <span className="admin-badge admin-badge-warn" title="Changes are only saved on this server">
      <CloudOff size={12} />
      Local only
    </span>
  );
}

export default function AdminPage({ onBack }) {
  const [password, setPassword] = useState(() => sessionStorage.getItem(SESSION_KEY) || '');
  const [passwordInput, setPasswordInput] = useState('');
  const [isAuthed, setIsAuthed] = useState(false);
  const [authLoading, setAuthLoading] = useState(() => Boolean(sessionStorage.getItem(SESSION_KEY)));
  const [authError, setAuthError] = useState('');

  const [activeTab, setActiveTab] = useState('faqs');
  const [status, setStatus] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [faqs, setFaqs] = useState([]);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null); // { type: 'success' | 'warning' | 'error', text }

  // Q&A form
  const [faqFormOpen, setFaqFormOpen] = useState(() => window.matchMedia(DESKTOP_QUERY).matches);
  const [faqSearch, setFaqSearch] = useState('');
  const [faqFilter, setFaqFilter] = useState('All');
  const [editingFaqId, setEditingFaqId] = useState(null);
  const [faqCategory, setFaqCategory] = useState('Project Support');
  const [faqQuestion, setFaqQuestion] = useState('');
  const [faqAnswer, setFaqAnswer] = useState('');
  const faqFormRef = useRef(null);

  // Documents
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [docFilename, setDocFilename] = useState('');
  const [docContent, setDocContent] = useState('');
  const [docOriginal, setDocOriginal] = useState('');
  const [docMode, setDocMode] = useState('preview');
  const [docLoading, setDocLoading] = useState(false);

  const showNotice = (type, text) => setNotice({ type, text });

  // Success messages clear themselves; warnings and errors stay until dismissed
  useEffect(() => {
    if (notice?.type !== 'success') return undefined;
    const timer = setTimeout(() => setNotice(null), 5000);
    return () => clearTimeout(timer);
  }, [notice]);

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

  const enterDashboard = useCallback(
    async (pwd) => {
      setPassword(pwd);
      setIsAuthed(true);
      const docs = await loadAll(pwd);
      if (docs.length > 0) openDocument(pwd, docs[0].filename);
    },
    [loadAll, openDocument]
  );

  // Reuse the password saved for this browser tab
  useEffect(() => {
    const saved = sessionStorage.getItem(SESSION_KEY);
    if (!saved) return undefined;
    let active = true;
    (async () => {
      try {
        await verifyAdmin(saved);
        if (active) await enterDashboard(saved);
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
  }, [enterDashboard]);

  const handleLogin = async (e) => {
    e.preventDefault();
    if (!passwordInput.trim()) return;
    setAuthLoading(true);
    setAuthError('');
    try {
      await verifyAdmin(passwordInput);
      sessionStorage.setItem(SESSION_KEY, passwordInput);
      const pwd = passwordInput;
      setPasswordInput('');
      await enterDashboard(pwd);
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

  const reportResult = (actionLabel, result) => {
    const cloudOn = Boolean(status?.supabase_configured || status?.github_configured);
    const failed = cloudOn && !result.github_synced;
    const detail = failed && result.github_message ? ` ${result.github_message}` : '';
    showNotice(failed ? 'warning' : 'success', `${actionLabel}.${detail}`);
  };

  // --- Q&As ----------------------------------------------------------------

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
    setFaqFormOpen(true);
    requestAnimationFrame(() => {
      faqFormRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  };

  const handleSaveFaq = async (e) => {
    e.preventDefault();
    if (!faqQuestion.trim() || !faqAnswer.trim()) return;
    setBusy(true);
    try {
      const payload = {
        question: faqQuestion.trim(),
        answer: faqAnswer.trim(),
        category: faqCategory || 'General',
      };
      const result = editingFaqId
        ? await updateFaq(password, editingFaqId, payload)
        : await addFaq(password, payload);
      setFaqs(result.faqs || []);
      await loadAll(password);
      if (selectedDoc === 'faqs.md') openDocument(password, 'faqs.md');
      reportResult(editingFaqId ? 'Q&A updated' : 'Q&A added', result);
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
      reportResult('Q&A deleted', result);
    } catch (err) {
      showNotice('error', err.message);
    } finally {
      setBusy(false);
    }
  };

  // --- Documents -------------------------------------------------------------

  const handleNewDocument = () => {
    setSelectedDoc(NEW_DOC);
    setDocFilename('');
    setDocContent('# New Guide Title\n\n## Overview\n\nWrite clear details here so EPBot can answer questions about this topic.\n');
    setDocOriginal('');
    setDocMode('edit');
  };

  const handleSelectDoc = (value) => {
    if (value === NEW_DOC) handleNewDocument();
    else openDocument(password, value);
  };

  const handleSaveDocument = async () => {
    const target = selectedDoc === NEW_DOC ? docFilename.trim() : selectedDoc;
    if (!target) {
      showNotice('error', 'Enter a filename, for example project_support.md');
      return;
    }
    if (!docContent.trim()) {
      showNotice('error', 'The document is empty.');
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
      reportResult(`${result.filename} saved`, result);
    } catch (err) {
      showNotice('error', err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteDocument = async () => {
    if (!selectedDoc || selectedDoc === NEW_DOC) return;
    if (!window.confirm(`Delete "${selectedDoc}"? EPBot will stop using it right away.`)) return;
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
      reportResult(`${result.filename} deleted`, result);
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
      showNotice('success', `Knowledge base re-indexed (${result.chunks_indexed} chunks).`);
    } catch (err) {
      showNotice('error', err.message);
    } finally {
      setBusy(false);
    }
  };

  // --- Login -----------------------------------------------------------------

  if (!isAuthed) {
    return (
      <div className="admin-shell admin-login-shell">
        <div className="admin-login-card">
          <div className="admin-login-icon">
            <Lock size={22} />
          </div>
          <h1>EPBot Admin</h1>
          <p className="admin-muted">Sign in to manage the knowledge base and Q&amp;As.</p>

          <form onSubmit={handleLogin} className="admin-login-form">
            <label className="admin-label" htmlFor="admin-password">Password</label>
            <input
              id="admin-password"
              type="password"
              className="admin-input"
              placeholder="Enter admin password"
              value={passwordInput}
              onChange={(e) => setPasswordInput(e.target.value)}
              disabled={authLoading}
              autoComplete="current-password"
              autoFocus
            />
            {authError && (
              <div className="admin-notice admin-notice-error" role="alert">
                <AlertCircle size={16} />
                <span>{authError}</span>
              </div>
            )}
            <button
              type="submit"
              className="admin-btn admin-btn-primary admin-btn-block"
              disabled={authLoading || !passwordInput.trim()}
            >
              {authLoading ? 'Signing in…' : 'Sign in'}
            </button>
          </form>

          <button type="button" className="admin-text-btn" onClick={onBack}>
            <ArrowLeft size={14} />
            Back to chat
          </button>
        </div>
      </div>
    );
  }

  // --- Dashboard -------------------------------------------------------------

  const categoryCounts = faqs.reduce((acc, item) => {
    const cat = item.category || 'General';
    acc[cat] = (acc[cat] || 0) + 1;
    return acc;
  }, {});
  const filterOptions = ['All', ...Object.keys(categoryCounts).sort()];

  const query = faqSearch.trim().toLowerCase();
  const filteredFaqs = faqs.filter((item) => {
    if (faqFilter !== 'All' && (item.category || 'General') !== faqFilter) return false;
    if (!query) return true;
    return (
      item.question.toLowerCase().includes(query) ||
      item.answer.toLowerCase().includes(query) ||
      (item.category || '').toLowerCase().includes(query)
    );
  });

  const hasUnsavedDoc = docContent !== docOriginal;
  const isNewDoc = selectedDoc === NEW_DOC;

  return (
    <div className="admin-shell">
      <header className="admin-header">
        <div className="admin-header-inner">
          <div className="admin-header-left">
            <button
              type="button"
              className="admin-icon-btn"
              onClick={onBack}
              title="Back to chat"
              aria-label="Back to chat"
            >
              <ArrowLeft size={18} />
            </button>
            <div className="admin-header-title">
              <h1>EPBot Admin</h1>
              <StorageBadge status={status} />
            </div>
          </div>

          <div className="admin-header-right">
            <button
              type="button"
              className="admin-btn admin-btn-secondary"
              onClick={handleReindex}
              disabled={busy}
              title="Rebuild the search index from all documents"
            >
              <RefreshCw size={15} className={busy ? 'admin-spin' : ''} />
              <span className="admin-hide-sm">Re-index</span>
            </button>
            <button
              type="button"
              className="admin-icon-btn"
              onClick={handleLogout}
              title="Sign out"
              aria-label="Sign out"
            >
              <LogOut size={17} />
            </button>
          </div>
        </div>
      </header>

      <main className="admin-main">
        <section className="admin-stats" aria-label="Knowledge base summary">
          <div className="admin-stat">
            <span className="admin-stat-icon"><FileText size={16} /></span>
            <div>
              <span className="admin-stat-value">{status?.documents_count ?? documents.length}</span>
              <span className="admin-stat-label">Documents</span>
            </div>
          </div>
          <div className="admin-stat">
            <span className="admin-stat-icon"><HelpCircle size={16} /></span>
            <div>
              <span className="admin-stat-value">{status?.faqs_count ?? faqs.length}</span>
              <span className="admin-stat-label">Q&amp;As</span>
            </div>
          </div>
          <div className="admin-stat">
            <span className="admin-stat-icon"><Layers size={16} /></span>
            <div>
              <span className="admin-stat-value">{status?.chunks_count ?? 0}</span>
              <span className="admin-stat-label">Indexed chunks</span>
            </div>
          </div>
        </section>

        {notice && (
          <div className={`admin-notice admin-notice-${notice.type}`} role="status">
            {notice.type === 'success' ? <CheckCircle2 size={16} /> : <AlertCircle size={16} />}
            <span>{notice.text}</span>
            <button
              type="button"
              className="admin-notice-close"
              onClick={() => setNotice(null)}
              aria-label="Dismiss"
            >
              <X size={14} />
            </button>
          </div>
        )}

        <nav className="admin-tabs" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'faqs'}
            className={`admin-tab ${activeTab === 'faqs' ? 'is-active' : ''}`}
            onClick={() => setActiveTab('faqs')}
          >
            <HelpCircle size={15} />
            Q&amp;As
            <span className="admin-tab-count">{faqs.length}</span>
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'documents'}
            className={`admin-tab ${activeTab === 'documents' ? 'is-active' : ''}`}
            onClick={() => setActiveTab('documents')}
          >
            <BookOpen size={15} />
            Documents
            <span className="admin-tab-count">{documents.length}</span>
          </button>
        </nav>

        {activeTab === 'faqs' ? (
          <div className="admin-faq-layout">
            <form
              ref={faqFormRef}
              className={`admin-panel admin-faq-form ${faqFormOpen ? 'is-open' : ''}`}
              onSubmit={handleSaveFaq}
            >
              <button
                type="button"
                className="admin-panel-toggle"
                onClick={() => setFaqFormOpen((open) => !open)}
                aria-expanded={faqFormOpen}
              >
                <span className="admin-panel-title">
                  {editingFaqId ? <Edit3 size={16} /> : <Plus size={16} />}
                  {editingFaqId ? 'Edit Q&A' : 'Add a Q&A'}
                </span>
                <ChevronDown size={16} className="admin-chevron" />
              </button>

              {faqFormOpen && (
                <div className="admin-panel-body">
                  <div className="admin-field">
                    <label className="admin-label" htmlFor="faq-category">Category</label>
                    <select
                      id="faq-category"
                      className="admin-input"
                      value={FAQ_CATEGORIES.includes(faqCategory) ? faqCategory : 'General'}
                      onChange={(e) => setFaqCategory(e.target.value)}
                      disabled={busy}
                    >
                      {FAQ_CATEGORIES.map((cat) => (
                        <option key={cat} value={cat}>{cat}</option>
                      ))}
                    </select>
                  </div>

                  <div className="admin-field">
                    <label className="admin-label" htmlFor="faq-question">Question</label>
                    <input
                      id="faq-question"
                      type="text"
                      className="admin-input"
                      placeholder="e.g. What should I bring to orientation?"
                      value={faqQuestion}
                      onChange={(e) => setFaqQuestion(e.target.value)}
                      disabled={busy}
                      required
                    />
                  </div>

                  <div className="admin-field">
                    <label className="admin-label" htmlFor="faq-answer">Answer</label>
                    <textarea
                      id="faq-answer"
                      className="admin-input admin-textarea"
                      rows={7}
                      placeholder="Write a clear answer. Markdown is supported: **bold**, - bullet lists, links."
                      value={faqAnswer}
                      onChange={(e) => setFaqAnswer(e.target.value)}
                      disabled={busy}
                      required
                    />
                    <span className="admin-hint">Tip: leave a blank line before a bullet list.</span>
                  </div>

                  <div className="admin-form-actions">
                    {editingFaqId && (
                      <button
                        type="button"
                        className="admin-btn admin-btn-ghost"
                        onClick={resetFaqForm}
                        disabled={busy}
                      >
                        Cancel
                      </button>
                    )}
                    <button
                      type="submit"
                      className="admin-btn admin-btn-primary"
                      disabled={busy || !faqQuestion.trim() || !faqAnswer.trim()}
                    >
                      {editingFaqId ? <Save size={15} /> : <Plus size={15} />}
                      {busy ? 'Saving…' : editingFaqId ? 'Save changes' : 'Add Q&A'}
                    </button>
                  </div>
                </div>
              )}
            </form>

            <section className="admin-faq-list-pane">
              <div className="admin-toolbar">
                <div className="admin-search">
                  <Search size={15} />
                  <input
                    type="search"
                    placeholder="Search questions and answers"
                    value={faqSearch}
                    onChange={(e) => setFaqSearch(e.target.value)}
                    aria-label="Search Q&As"
                  />
                </div>
                <div className="admin-chips" role="group" aria-label="Filter by category">
                  {filterOptions.map((cat) => (
                    <button
                      key={cat}
                      type="button"
                      className={`admin-chip ${faqFilter === cat ? 'is-active' : ''}`}
                      onClick={() => setFaqFilter(cat)}
                    >
                      {cat}
                      <span className="admin-chip-count">
                        {cat === 'All' ? faqs.length : categoryCounts[cat]}
                      </span>
                    </button>
                  ))}
                </div>
              </div>

              {filteredFaqs.length === 0 ? (
                <div className="admin-empty">
                  <HelpCircle size={26} />
                  <p>
                    {faqs.length === 0
                      ? 'No Q&As yet. Add one and EPBot will start using it right away.'
                      : 'No Q&As match your search.'}
                  </p>
                </div>
              ) : (
                <ul className="admin-faq-list">
                  {filteredFaqs.map((faq) => (
                    <li
                      key={faq.id}
                      className={`admin-panel admin-faq-card ${editingFaqId === faq.id ? 'is-editing' : ''}`}
                    >
                      <div className="admin-faq-card-head">
                        <span className="admin-category">{faq.category}</span>
                        <div className="admin-card-actions">
                          <button
                            type="button"
                            className="admin-icon-btn admin-icon-btn-sm"
                            onClick={() => handleStartEditFaq(faq)}
                            disabled={busy}
                            title="Edit"
                            aria-label={`Edit: ${faq.question}`}
                          >
                            <Edit3 size={15} />
                          </button>
                          <button
                            type="button"
                            className="admin-icon-btn admin-icon-btn-sm admin-icon-btn-danger"
                            onClick={() => handleDeleteFaq(faq)}
                            disabled={busy}
                            title="Delete"
                            aria-label={`Delete: ${faq.question}`}
                          >
                            <Trash2 size={15} />
                          </button>
                        </div>
                      </div>
                      <h3 className="admin-faq-question">{faq.question}</h3>
                      <Prose>{faq.answer}</Prose>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>
        ) : (
          <div className="admin-docs-layout">
            <aside className="admin-panel admin-docs-sidebar">
              <div className="admin-panel-header">
                <span className="admin-panel-title">
                  <BookOpen size={16} />
                  Documents
                </span>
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

              {/* Phones get a dropdown instead of the list */}
              <div className="admin-doc-select-wrap">
                <select
                  className="admin-input"
                  value={selectedDoc || ''}
                  onChange={(e) => handleSelectDoc(e.target.value)}
                  aria-label="Choose a document"
                >
                  {!selectedDoc && <option value="" disabled>Choose a document</option>}
                  {documents.map((doc) => (
                    <option key={doc.filename} value={doc.filename}>{doc.title}</option>
                  ))}
                  {isNewDoc && <option value={NEW_DOC}>New document</option>}
                </select>
              </div>

              <ul className="admin-doc-list">
                {documents.map((doc) => (
                  <li key={doc.filename}>
                    <button
                      type="button"
                      className={`admin-doc-item ${selectedDoc === doc.filename ? 'is-active' : ''}`}
                      onClick={() => openDocument(password, doc.filename)}
                    >
                      <FileText size={16} />
                      <span className="admin-doc-text">
                        <span className="admin-doc-title">{doc.title}</span>
                        <span className="admin-doc-meta">
                          {doc.filename} · {formatBytes(doc.size_bytes)}
                        </span>
                        {doc.is_faq_file && <span className="admin-doc-tag">Managed in Q&amp;As tab</span>}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
            </aside>

            <section className="admin-panel admin-editor">
              {!selectedDoc ? (
                <div className="admin-empty">
                  <BookOpen size={26} />
                  <p>Select a document or create a new one.</p>
                </div>
              ) : (
                <>
                  <div className="admin-editor-head">
                    {isNewDoc ? (
                      <div className="admin-field admin-field-inline">
                        <label className="admin-label" htmlFor="doc-filename">Filename</label>
                        <input
                          id="doc-filename"
                          type="text"
                          className="admin-input"
                          placeholder="project_support.md"
                          value={docFilename}
                          onChange={(e) => setDocFilename(e.target.value)}
                          disabled={busy}
                        />
                      </div>
                    ) : (
                      <div className="admin-editor-name">
                        <FileText size={16} />
                        <span>{selectedDoc}</span>
                        {hasUnsavedDoc && <span className="admin-badge admin-badge-warn">Unsaved</span>}
                      </div>
                    )}

                    <div className="admin-editor-actions">
                      <div className="admin-segmented" role="group" aria-label="View mode">
                        <button
                          type="button"
                          className={docMode === 'preview' ? 'is-active' : ''}
                          onClick={() => setDocMode('preview')}
                        >
                          <Eye size={14} />
                          Preview
                        </button>
                        <button
                          type="button"
                          className={docMode === 'edit' ? 'is-active' : ''}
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
                        disabled={busy || docLoading || (!isNewDoc && !hasUnsavedDoc)}
                      >
                        <Save size={14} />
                        {busy ? 'Saving…' : 'Save'}
                      </button>

                      {!isNewDoc && (
                        <button
                          type="button"
                          className="admin-icon-btn admin-icon-btn-sm admin-icon-btn-danger"
                          onClick={handleDeleteDocument}
                          disabled={busy || docLoading}
                          title="Delete document"
                          aria-label="Delete document"
                        >
                          <Trash2 size={15} />
                        </button>
                      )}
                    </div>
                  </div>

                  {docLoading ? (
                    <div className="admin-empty">Loading…</div>
                  ) : docMode === 'edit' ? (
                    <textarea
                      className="admin-code-editor"
                      value={docContent}
                      onChange={(e) => setDocContent(e.target.value)}
                      disabled={busy}
                      spellCheck="false"
                      aria-label="Document content (Markdown)"
                    />
                  ) : (
                    <div className="admin-preview">
                      <Prose>{docContent}</Prose>
                    </div>
                  )}
                </>
              )}
            </section>
          </div>
        )}
      </main>
    </div>
  );
}
