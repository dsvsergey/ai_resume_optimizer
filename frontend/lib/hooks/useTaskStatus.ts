import { useQuery } from "@tanstack/react-query";
import { useSession } from "next-auth/react";
import { api } from "@/lib/api";

export function useTaskStatus(taskId: string | null) {
  const { data: session } = useSession();

  return useQuery({
    queryKey: ["task", taskId],
    queryFn: () => api.getTaskStatus(taskId!, session!),
    enabled: !!taskId && !!session,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "completed" || status === "failed" ? false : 2000;
    },
    staleTime: 0,
  });
}
