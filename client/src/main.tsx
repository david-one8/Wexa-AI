import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { RouterProvider } from 'react-router-dom'
import { QueryClientProvider } from '@tanstack/react-query'

import './styles/global.css'
import { queryClient } from './lib/queryClient'
import { ConnectionStatusProvider } from './lib/ConnectionStatus'
import { router } from './router'

const root = document.getElementById('root')
if (!root) throw new Error('#root not found in index.html')

createRoot(root).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      {/* Inside QueryClientProvider: the connection watcher invalidates all
          queries on recovery, so it needs the client. */}
      <ConnectionStatusProvider>
        <RouterProvider router={router} />
      </ConnectionStatusProvider>
    </QueryClientProvider>
  </StrictMode>,
)
