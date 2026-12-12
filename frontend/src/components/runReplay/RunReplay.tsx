import { ButtonsReplay } from "@/components/buttonsReplay/ButtonsReplay";
import { ReplayProgress } from "@/components/replayProgress/ReplayProgress";
import { ReplayStepProgress } from "@/components/replayStepProgress/ReplayStepProgress";
import type {
  ReplayModeType,
  ReplayProgressType,
  RewriteValues,
  RunStatusType,
} from "@/types/types";
import { useMutation } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { io } from "socket.io-client";
import { API_CONFIG } from "@/config/api";
import { REWRITE_KEYS } from "@/constants/rewriteKeys";

interface IRunReplayProps {
  selectedInterface: string | null;
  rewrites: RewriteValues;
  stepIndex: number;
  setStepIndex: (index: number) => void;
  selectedMode: ReplayModeType;
  selectFile: string | null;
  filterIndex: number | null;
  filterRange: string;
}

export const RunReplay = ({
  selectedInterface,
  rewrites,
  stepIndex,
  setStepIndex,
  selectedMode,
  selectFile,
  filterIndex,
  filterRange,
}: IRunReplayProps) => {
  const [clientSid, setClientSid] = useState<string | null>(null);
  const [socketData, setSocketData] = useState<ReplayProgressType | null>(null);
  const [running, setRunning] = useState(false);
  const socketRef = useRef<ReturnType<typeof io> | null>(null);

  useEffect(() => {
    const socket = io(API_CONFIG.SOCKET_URL, { autoConnect: true });
    socketRef.current = socket;
    const replayProgress = (data: ReplayProgressType) => {
      setSocketData(data);
    };

    const handleStatus = (data: RunStatusType) => {
      setRunning(data.running);
      if (!data.running) setSocketData(null);
    };

    const handleConnect = () => {
      // Request current status when connecting
      socket.emit("get_status");
    };

    const handleSid = ({ sid }: { sid: string }) => {
      setClientSid(sid);
    };

    socket.on("connect", handleConnect);
    socket.on("sid", handleSid);
    socket.on("replay_progress", replayProgress);
    socket.on("run_status", handleStatus);

    const handleUnload = () => socket.emit("stop_replay");
    window.addEventListener("beforeunload", handleUnload);

    return () => {
      socket.off("connect", handleConnect);
      socket.off("sid", handleSid);
      socket.off("replay_progress", replayProgress);
      socket.off("run_status", handleStatus);
      window.removeEventListener("beforeunload", handleUnload);
      socket.emit("stop_replay");
      socket.disconnect();
    };
  }, []);

  const runMutation = useMutation({
    mutationFn: async (file: string) => {
      // Nom du mode dans l'UI -> valeur attendue par POST /api/replay (step garde sa propre route)
      const replayModes: Record<string, string> = {
        realTime: "realtime",
        fast: "faster",
        fastest: "fastest",
      };
      const formData = new FormData();
      formData.append("file", file ?? "");
      formData.append("iface", selectedInterface ?? "");
      formData.append("sid", clientSid ?? "");
      for (const key of REWRITE_KEYS) {
        formData.append(key, JSON.stringify(rewrites.rewrites[key]));
      }

      // For step mode, use stepIndex; otherwise use filterIndex or filterRange
      if (selectedMode === "step") {
        formData.append("index", stepIndex.toString());
      } else {
        formData.append("mode", replayModes[selectedMode]);
        if (filterIndex !== null) {
          formData.append("index", filterIndex.toString());
        } else if (filterRange !== "") {
          formData.append("range", filterRange);
        }
      }

      const url =
        selectedMode === "step"
          ? `${API_CONFIG.API_BASE}/replay-step/`
          : `${API_CONFIG.API_BASE}/replay`;
      const res = await fetch(url, {
        method: "POST",
        body: formData,
      });

      if (!res.ok) throw new Error("Erreur API");

      return res.json();
    },
  });

  return (
    <div className="flex flex-col gap-10 w-full">
      <ButtonsReplay
        selectedMode={selectedMode}
        running={running}
        runMutation={runMutation}
        selectFile={selectFile}
        selectedInterface={selectedInterface}
        socket={{ emit: (event: string) => socketRef.current?.emit(event) }}
        setStepIndex={setStepIndex}
        stepIndex={stepIndex}
      />
      {selectedMode === "step" ? (
        <ReplayStepProgress mutation={runMutation} />
      ) : (
        <ReplayProgress
          socketData={socketData}
          mode={selectedMode}
          loading={runMutation.isPending}
        />
      )}
    </div>
  );
};
