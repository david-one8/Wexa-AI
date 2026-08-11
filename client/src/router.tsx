import { createBrowserRouter, Navigate } from 'react-router-dom'
import { App } from './App'
import { RouteError } from './components/RouteError'
import { Placeholder } from './routes/Placeholder'
import { Overview } from './routes/Overview'
import { Advisories } from './routes/Advisories'
import { BlastRadius } from './routes/BlastRadius'
import { Services } from './routes/Services'
import { ServiceProfile } from './routes/ServiceProfile'
import { Packages, PackageProfile } from './routes/Packages'
import { Risk } from './routes/Risk'
import { Paths } from './routes/Paths'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <App />,
    errorElement: <RouteError />,
    children: [
      { index: true, element: <Overview /> },
      { path: 'advisories', element: <Advisories /> },
      { path: 'advisories/:id', element: <BlastRadius /> },
      { path: 'services', element: <Services /> },
      { path: 'services/:slug', element: <ServiceProfile /> },
      { path: 'packages', element: <Packages /> },
      // Package ids contain a colon and a slash-free scope, so the wildcard
      // segment keeps `npm:@scope/name` intact.
      { path: 'packages/*', element: <PackageProfile /> },
      { path: 'risk', element: <Navigate to="/risk/maintainers" replace /> },
      { path: 'risk/:lens', element: <Risk /> },
      { path: 'paths', element: <Paths /> },
      { path: '*', element: <Placeholder title="Not found" phase="" /> },
    ],
  },
])
