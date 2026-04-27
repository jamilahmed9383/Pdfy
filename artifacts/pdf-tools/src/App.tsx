import { Switch, Route, Router as WouterRouter } from "wouter";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import NotFound from "@/pages/not-found";
import Home from "@/pages/home";
import Merge from "@/pages/merge";
import Split from "@/pages/split";
import Extract from "@/pages/extract";
import PdfToJpg from "@/pages/pdf-to-jpg";
import PdfToWord from "@/pages/pdf-to-word";
import PdfToPowerpoint from "@/pages/pdf-to-powerpoint";
import Edit from "@/pages/edit";

const queryClient = new QueryClient();

function Router() {
  return (
    <Switch>
      <Route path="/" component={Home} />
      <Route path="/merge" component={Merge} />
      <Route path="/split" component={Split} />
      <Route path="/extract" component={Extract} />
      <Route path="/pdf-to-jpg" component={PdfToJpg} />
      <Route path="/pdf-to-word" component={PdfToWord} />
      <Route path="/pdf-to-powerpoint" component={PdfToPowerpoint} />
      <Route path="/edit" component={Edit} />
      <Route component={NotFound} />
    </Switch>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <WouterRouter base={import.meta.env.BASE_URL.replace(/\/$/, "")}>
          <Router />
        </WouterRouter>
        <Toaster />
      </TooltipProvider>
    </QueryClientProvider>
  );
}

export default App;
