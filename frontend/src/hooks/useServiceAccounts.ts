/** React Query hooks for service account API integration. */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '../services/apiClient';
import type {
  ServiceAccountRequest,
  ChatMessageResponse,
  ManifestResponse,
} from '../types/api';

// Query keys
export const serviceAccountKeys = {
  all: ['service-accounts'] as const,
  lists: () => [...serviceAccountKeys.all, 'list'] as const,
  list: (filters: any) => [...serviceAccountKeys.lists(), filters] as const,
  details: () => [...serviceAccountKeys.all, 'detail'] as const,
  detail: (id: number) => [...serviceAccountKeys.details(), id] as const,
};

// List service account requests
export function useServiceAccounts(filters?: { status?: string; cluster_id?: number; environment?: string }) {
  return useQuery({
    queryKey: serviceAccountKeys.list(filters),
    queryFn: () => apiClient.get<ServiceAccountRequest[]>('/api/service-accounts', { params: filters }),
  });
}

// Get single service account request
export function useServiceAccount(id: number) {
  return useQuery({
    queryKey: serviceAccountKeys.detail(id),
    queryFn: () => apiClient.get<ServiceAccountRequest>(`/api/service-accounts/${id}`),
    enabled: !!id,
  });
}

// Create service account request
export function useCreateServiceAccount() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (data: Partial<ServiceAccountRequest>) =>
      apiClient.post<ServiceAccountRequest>('/api/service-accounts/request', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: serviceAccountKeys.lists() });
    },
  });
}

// Chat mutation
export function useChatMessage() {
  return useMutation({
    mutationFn: ({ requestId, message }: { requestId: number; message: string }) =>
      apiClient.post<ChatMessageResponse>(`/api/service-accounts/${requestId}/chat`, { message }),
  });
}

// Confirm request
export function useConfirmRequest() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (requestId: number) =>
      apiClient.post<ManifestResponse>(`/api/service-accounts/${requestId}/confirm`, {}),
    onSuccess: (_, requestId) => {
      queryClient.invalidateQueries({ queryKey: serviceAccountKeys.detail(requestId) });
    },
  });
}

// Apply manifests
export function useApplyManifests() {
  return useMutation({
    mutationFn: ({ requestId, clusterId, dryRun }: { requestId: number; clusterId: string; dryRun: boolean }) =>
      apiClient.post(`/api/service-accounts/${requestId}/apply`, {
        cluster_id: clusterId,
        dry_run: dryRun,
      }),
  });
}

