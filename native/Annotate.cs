using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.Runtime;
using Autodesk.AutoCAD.EditorInput;
using System;
using System.Globalization;

// Experimental Windows postprocessor. Does not save. All changes in one transaction.
public class FoundationAnnotation {
    [CommandMethod("FDANNOTATE")]
    public static void Annotate() {
        var doc = Application.DocumentManager.MdiActiveDocument;
        var db = doc.Database;
        var ed = doc.Editor;
        var prompt = ed.GetInteger(new PromptIntegerOptions("\nOriginal V4 sheet denominator: ") {
            AllowNegative=false, AllowZero=false });
        if (prompt.Status!=PromptStatus.OK) return;
        int n=prompt.Value;
        // Combined files contain several regions with distinct scales. Never
        // bulk-annotate all model-space entities at one denominator.
        var selection=ed.GetSelection(new PromptSelectionOptions {
            MessageForAdding="\nSelect FND text/dimensions/leaders from ONE model region: " });
        if(selection.Status!=PromptStatus.OK)return;
        using(var tx=db.TransactionManager.StartTransaction()) {
            var table=(BlockTable)tx.GetObject(db.BlockTableId,OpenMode.ForRead);
            var space=(BlockTableRecord)tx.GetObject(table[BlockTableRecord.ModelSpace],OpenMode.ForRead);
            var styles=(DimStyleTable)tx.GetObject(db.DimStyleTableId,OpenMode.ForRead);
            if(!table.Has("SS-A3") || !styles.Has("FND-MM-"+n)) {
                ed.WriteMessage("\nUse a V4 sheet and its actual denominator.");return;
            }
            var collection=db.ObjectContextManager.GetContextCollection("ACDB_ANNOTATIONSCALES");
            string key="1:"+n;
            if(!collection.HasContext(key)) {
                using(var sc=new AnnotationScale {Name=key,PaperUnits=1,DrawingUnits=n})
                    collection.AddContext(sc);
            }
            using(var context=(AnnotationScale)collection.GetContext(key)) {
                if(Math.Abs(context.DrawingUnits/context.PaperUnits-n)>1e-7)
                    throw new InvalidOperationException("Inconsistent scale");
                db.Cannoscale=context;
                int count=0;
                foreach(ObjectId id in selection.Value.GetObjectIds()) {
                    var ent=tx.GetObject(id,OpenMode.ForRead) as Entity;
                    if(ent==null || ent.OwnerId!=space.ObjectId || !ent.Layer.StartsWith("FND-"))continue;
                    if(!(ent is Dimension || ent is DBText || ent is Leader || ent is MLeader))continue;
                    if(ent.Annotative==AnnotativeStates.NotApplicable)continue;
                    if(ent is Dimension dim && dim.DimensionStyle!=styles["FND-MM-"+n] &&
                       (!styles.Has("Equipment-"+n) || dim.DimensionStyle!=styles["Equipment-"+n]))
                        throw new InvalidOperationException("Mixed dimension scales in selection");
                    ent.UpgradeOpen();
                    if(ent.Annotative!=AnnotativeStates.True)
                        ent.Annotative=AnnotativeStates.True;
                    if(!ent.HasContext(context)) ent.AddContext(context);
                    if(!ent.HasContext(context))throw new InvalidOperationException("Missing annotation context");
                    count++;
                }
                ed.WriteMessage("\nAnnotation context set on "+count+" entities. Match viewport annotation scale, check heights and plot before saving a copy.");
            }
            tx.Commit();
        }
        ed.Regen();
    }
}
