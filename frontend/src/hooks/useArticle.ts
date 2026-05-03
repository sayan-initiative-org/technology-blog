import { useQuery } from '@tanstack/react-query'
import { getArticle } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'

export function useArticle(slug: string) {
  return useQuery({
    queryKey: queryKeys.article(slug),
    queryFn: () => getArticle(slug),
    enabled: slug.length > 0,
  })
}
