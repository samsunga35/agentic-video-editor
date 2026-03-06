/**
 * Custom hook for polling job status.
 * Automatically polls for job updates and calls callbacks on completion/failure.
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import { getJobStatus } from '@/services/api';
import { Job } from '@/types';

interface UseJobPollingOptions {
  interval?: number; // Polling interval in ms (default: 2000)
  onComplete?: (job: Job) => void;
  onFailed?: (job: Job) => void;
  maxAttempts?: number; // Maximum polling attempts (default: 300 = 10 minutes)
}

interface UseJobPollingReturn {
  job: Job | null;
  isPolling: boolean;
  startPolling: (jobId: string) => void;
  stopPolling: () => void;
  error: string | null;
}

export const useJobPolling = (options: UseJobPollingOptions = {}): UseJobPollingReturn => {
  const {
    interval = 2000,
    onComplete,
    onFailed,
    maxAttempts = 300,
  } = options;

  const [job, setJob] = useState<Job | null>(null);
  const [isPolling, setIsPolling] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  const pollingRef = useRef<NodeJS.Timeout | null>(null);
  const attemptsRef = useRef(0);
  const currentJobIdRef = useRef<string | null>(null);

  const stopPolling = useCallback(() => {
    if (pollingRef.current) {
      clearInterval(pollingRef.current);
      pollingRef.current = null;
    }
    setIsPolling(false);
    attemptsRef.current = 0;
  }, []);

  const pollJobStatus = useCallback(async (jobId: string) => {
    try {
      const jobData = await getJobStatus(jobId);
      setJob(jobData);
      attemptsRef.current += 1;

      // Check if job is complete or failed
      if (jobData.status === 'completed') {
        stopPolling();
        onComplete?.(jobData);
      } else if (jobData.status === 'failed') {
        stopPolling();
        onFailed?.(jobData);
      } else if (attemptsRef.current >= maxAttempts) {
        stopPolling();
        setError('Polling timeout exceeded');
      }
    } catch (err) {
      console.error('Error polling job status:', err);
      // Don't stop polling on error, retry next interval
    }
  }, [maxAttempts, onComplete, onFailed, stopPolling]);

  const startPolling = useCallback((jobId: string) => {
    // Stop any existing polling
    stopPolling();
    
    currentJobIdRef.current = jobId;
    setIsPolling(true);
    setError(null);
    attemptsRef.current = 0;

    // Poll immediately
    pollJobStatus(jobId);

    // Set up interval
    pollingRef.current = setInterval(() => {
      pollJobStatus(jobId);
    }, interval);
  }, [interval, pollJobStatus, stopPolling]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopPolling();
    };
  }, [stopPolling]);

  return {
    job,
    isPolling,
    startPolling,
    stopPolling,
    error,
  };
};

export default useJobPolling;
