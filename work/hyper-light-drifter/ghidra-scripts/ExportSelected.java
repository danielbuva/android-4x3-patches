import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import java.io.*;
public class ExportSelected extends GhidraScript {
 public void run() throws Exception {
  String[] args=getScriptArgs();
  DecompInterface d=new DecompInterface();DecompileOptions opts=new DecompileOptions();opts.setMaxPayloadMBytes(768);d.setOptions(opts);d.openProgram(currentProgram);
  for(Function f:currentProgram.getFunctionManager().getFunctions(true)) {
   String n=f.getName(); boolean yes=false;
   for(int i=1;i<args.length;i++) if(n.contains(args[i])&&!f.isThunk())yes=true;
   if(!yes)continue;
   println("DECOMPILING "+n);
   DecompileResults r=d.decompileFunction(f,600,monitor);
   try(PrintWriter w=new PrintWriter(new File(args[0],Long.toHexString(f.getEntryPoint().getOffset())+".c"))) {
    w.println("// "+n); if(r.decompileCompleted())w.println(r.getDecompiledFunction().getC());else w.println(r.getErrorMessage());
   }
  }
  d.dispose();
 }
}
