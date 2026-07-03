declare global {
  interface Window {
    lazyData: Record<string, any>
  }

  type ElementsComponentType = React.ComponentType<any> | string
  type ElementsLoader = (element: string) => ElementsComponentType
  type ElementsRecord = Record<string, ElementsComponentType>
  type ElementsLoaderRecord = Record<string, ElementsLoader>
  type ElementsFunctionType = (...args: any[]) => any
  type ElementsSend = (payload: Record<string, any>) => void
}

export {}
