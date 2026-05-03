import { useQuery } from '@tanstack/react-query'
import { useState, useEffect } from 'react'
import { searchArticles } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'

export function useSearch(query: string) {
  const [debouncedQuery, setDebouncedQuery] = useState(query)

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedQuery(query), 300)
    return () => clearTimeout(timer)
  }, [query])

  return useQuery({
    queryKey: queryKeys.search(debouncedQuery),
    queryFn: () => searchArticles(debouncedQuery),
    enabled: debouncedQuery.length >= 2,
  })
}
