"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import {
  INVESTIGATION_STAGES,
  type InvestigationStage,
} from "@/constants/investigation";

import { createInvestigation } from "@/lib/investigation/client";

import type {
  Investigation,
  InvestigationState,
} from "@/types/investigation";

const STAGE_DURATION = 1200;

export function useInvestigation() {
  const [state, setState] = useState<InvestigationState>({
    query: "",
    stage: "planning",
    progress: 0,
  });

  const [isInvestigating, setIsInvestigating] = useState(false);
  const [isComplete, setIsComplete] = useState(false);
  const [investigation, setInvestigation] =
    useState<Investigation | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isApiReady, setIsApiReady] = useState(false);

  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const requestIdRef = useRef(0);

  const clearTimer = useCallback(() => {
    if (timerRef.current) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  const reset = useCallback(() => {
    requestIdRef.current += 1;
    clearTimer();

    setState({
      query: "",
      stage: "planning",
      progress: 0,
    });

    setInvestigation(null);
    setError(null);
    setIsApiReady(false);
    setIsInvestigating(false);
    setIsComplete(false);
  }, [clearTimer]);

  const startInvestigation = useCallback(
    (query: string) => {
      const trimmedQuery = query.trim();

      if (!trimmedQuery || isInvestigating) {
        return;
      }

      const requestId = ++requestIdRef.current;

      clearTimer();

      setState({
        query: trimmedQuery,
        stage: "planning",
        progress: 0,
      });

      setInvestigation(null);
      setError(null);
      setIsApiReady(false);
      setIsInvestigating(true);
      setIsComplete(false);

      void (async () => {
        try {
          const response = await createInvestigation({
            query: trimmedQuery,
          });

          if (requestIdRef.current !== requestId) {
            return;
          }

          setInvestigation(response.investigation);
          setIsApiReady(true);
        } catch (caughtError) {
          if (requestIdRef.current !== requestId) {
            return;
          }

          clearTimer();

          setError(
            caughtError instanceof Error
              ? caughtError.message
              : "Something went wrong while investigating.",
          );

          setIsInvestigating(false);
        }
      })();
    },
    [clearTimer, isInvestigating],
  );

  useEffect(() => {
    if (!isInvestigating) {
      return;
    }

    // Only finish after the API response has arrived.
    if (state.stage === "ready") {
      setIsInvestigating(false);
      setIsComplete(true);
      return;
    }

    // Stay on the final building stage until the API is ready.
    if (state.stage === "building" && !isApiReady) {
      return;
    }

    const currentIndex = INVESTIGATION_STAGES.indexOf(state.stage);

    if (currentIndex === -1) {
      return;
    }

    timerRef.current = setTimeout(() => {
      const nextStage =
        INVESTIGATION_STAGES[currentIndex + 1] as
          | InvestigationStage
          | undefined;

      if (!nextStage) {
        return;
      }

      setState((current) => ({
        ...current,
        stage: nextStage,
        progress: Math.round(
          ((currentIndex + 1) /
            (INVESTIGATION_STAGES.length - 1)) *
            100,
        ),
      }));

      timerRef.current = null;
    }, STAGE_DURATION);

    return clearTimer;
  }, [state.stage, isInvestigating, isApiReady, clearTimer]);

  return {
    state,
    isInvestigating,
    isComplete,
    investigation,
    error,
    startInvestigation,
    reset,
  };
}
