import React, { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useOutletContext, useParams } from "react-router-dom";
import ChatWorkspace from "../components/ChatWorkspace";
import VerificationPanel from "../components/VerificationPanel";
import { api } from "../services/api";

export default function ChatPage() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const { refreshHistory } = useOutletContext();

  const [activeSessionId, setActiveSessionId] = useState(sessionId || null);
  const [messages, setMessages] = useState([]);
  const [activeJobStatus, setActiveJobStatus] = useState(null);
  const [report, setReport] = useState(null);
  const [reportLoading, setReportLoading] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState(null);
  const [isReportDrawerOpen, setIsReportDrawerOpen] = useState(false);

  const pollTimerRef = useRef(null);

  const stopPolling = useCallback(() => {
    if (pollTimerRef.current) {
      clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  }, []);

  const fetchReport = useCallback(async (reportId) => {
    if (!reportId) return;
    setReportLoading(true);
    try {
      const data = await api.getReport(reportId);
      setReport(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setReportLoading(false);
    }
  }, []);

  const startPollingJob = useCallback(
    (jobId, targetSessionId) => {
      stopPolling();
      const poll = async () => {
        try {
          const job = await api.getJobStatus(jobId);
          setActiveJobStatus(job);
          if (job.status === "completed") {
            stopPolling();
            if (job.report_id) {
              await fetchReport(job.report_id);
            }
            if (targetSessionId) {
              const sess = await api.getSession(targetSessionId);
              setMessages(sess.messages || []);
            }
            refreshHistory();
          } else if (job.status === "failed") {
            stopPolling();
            if (targetSessionId) {
              const sess = await api.getSession(targetSessionId);
              setMessages(sess.messages || []);
            }
            refreshHistory();
          }
        } catch (err) {
          stopPolling();
          setError(err.message);
        }
      };

      poll();
      pollTimerRef.current = setInterval(poll, 2000);
    },
    [fetchReport, refreshHistory, stopPolling]
  );

  // Load session when URL param changes
  useEffect(() => {
    stopPolling();
    setError(null);

    if (!sessionId) {
      setActiveSessionId(null);
      setMessages([]);
      setReport(null);
      setActiveJobStatus(null);
      return;
    }

    setActiveSessionId(sessionId);
    api
      .getSession(sessionId)
      .then((sess) => {
        setMessages(sess.messages || []);
        if (sess.active_report_id) {
          fetchReport(sess.active_report_id);
        } else {
          setReport(null);
        }
        if (sess.active_job_id) {
          api.getJobStatus(sess.active_job_id).then((job) => {
            if (job.status === "queued" || job.status === "running") {
              setActiveJobStatus(job);
              startPollingJob(job.job_id, sessionId);
            } else {
              setActiveJobStatus(null);
            }
          }).catch(() => {});
        } else {
          setActiveJobStatus(null);
        }
      })
      .catch((err) => {
        setError(err.message);
      });

    return () => stopPolling();
  }, [sessionId, fetchReport, startPollingJob, stopPolling]);

  const handleSendMessage = async ({ content, job_url, job_description }) => {
    setError(null);
    setIsSending(true);
    try {
      let currentSessionId = activeSessionId;
      if (!currentSessionId) {
        const created = await api.createSession();
        currentSessionId = created.session_id;
        setActiveSessionId(currentSessionId);
        navigate(`/chat/${currentSessionId}`, { replace: true });
      }

      const res = await api.sendMessage(currentSessionId, {
        content,
        job_url,
        job_description,
      });

      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
      refreshHistory();

      if (res.job_id) {
        setReport(null);
        setActiveJobStatus({
          job_id: res.job_id,
          status: res.investigation_status || "queued",
          progress: 5,
          current_step: "Reading job listing",
          steps_completed: [],
        });
        startPollingJob(res.job_id, currentSessionId);
      } else if (res.report_id && !report) {
        fetchReport(res.report_id);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="flex flex-1 min-h-0 overflow-hidden">
      <ChatWorkspace
        messages={messages}
        activeJobStatus={activeJobStatus}
        isSending={isSending}
        error={error}
        onSendMessage={handleSendMessage}
        onOpenReportDrawer={() => setIsReportDrawerOpen(true)}
        hasReport={Boolean(report)}
      />
      <VerificationPanel
        report={report}
        isLoading={reportLoading}
        isOpenMobile={isReportDrawerOpen}
        onCloseMobile={() => setIsReportDrawerOpen(false)}
      />
    </div>
  );
}
