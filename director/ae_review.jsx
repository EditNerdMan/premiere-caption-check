// Run in After Effects with a new blank project. Pick ae_source.py's output.
// Only native AE save operations are used. Source projects are never saved.
(function () {
    if (!app.project || app.project.file || app.project.numItems || app.project.dirty) {
        alert("Start with an empty, unchanged project.");
        return;
    }
    var root = Folder.selectDialog("Choose the extracted AE directory");
    if (!root || !File(root.fsName + "/inventory.json").exists) return;
    var dest = Folder(root.fsName + "/Review_" + new Date().getTime());
    if (!dest.create()) throw Error("Cannot create review folder");
    function inspect(p) {
        var result = [], missing = 0, errors = 0, keys = 0, layers = 0, comps = [];
        function read(group) {
            for (var k=1; k<=group.numProperties; k++) {
                var x=group.property(k);
                if (!x) continue;
                result.push(x.matchName);
                if (x.propertyType !== PropertyType.PROPERTY) read(x);
                else {
                    if (x.canSetExpression && x.expressionEnabled && x.expressionError) errors++;
                    for (var j=1; j<=x.numKeys; j++) {
                        keys++;
                        result.push(x.keyTime(j).toFixed(6));
                    }
                }
            }
        }
        for (var i=1; i<=p.numItems; i++) {
            var c=p.item(i);
            if (c instanceof FootageItem && c.footageMissing) missing++;
            if (!(c instanceof CompItem)) continue;
            comps.push(c);
            result.push(c.name,c.width,c.height,c.duration,c.frameRate);
            for (var n=1;n<=c.numLayers;n++) {
                var layer=c.layer(n);
                layers++;
                result.push(layer.name,layer.inPoint,layer.outPoint,layer.enabled,layer.startTime);
                read(layer);
            }
        }
        return {signature:result.join("|"),missing:missing,errors:errors,keys:keys,layers:layers,comps:comps};
    }
    var dirs=root.getFiles(), done=0, failed=[];
    for (var d=0;d<dirs.length;d++) {
        var folder=dirs[d];
        if (!(folder instanceof Folder) || !/^\d+$/.test(folder.name)) continue;
        var files=folder.getFiles("*.aep");
        if (files.length!==1) {failed.push(folder.name);continue;}
        var source=files[0], p=null, output=File(dest.fsName+"/"+folder.name+".aep");
        if (output.exists || app.project.file || app.project.numItems || app.project.dirty) break;
        try {
            p=app.open(source);
            var before=inspect(p);
            if (!before.layers || before.missing || before.errors) throw Error("source dependencies");
            p.save(output);
            if (!p.file || p.file.fsName!==output.fsName) throw Error("save failed");
            p.close(CloseOptions.DO_NOT_SAVE_CHANGES);
            p=app.open(output);
            var after=inspect(p);
            if (before.signature!==after.signature || after.missing || after.errors) throw Error("drift");
            for (var j=0;j<after.comps.length;j++) {
                var comp=after.comps[j];
                if (comp.usedIn.length && !comp.motionGraphicsTemplateControllerCount) continue;
                var prefix=folder.name+"_"+j+"_L"+after.layers+"_K"+after.keys;
                for (var f=0;f<5;f++) {
                    var t=Math.max(0,comp.duration-comp.frameDuration)*f/4;
                    comp.saveFrameToPng(t,File(dest.fsName+"/"+prefix+"_"+f+".png"));
                }
            }
            done++;
        } catch (e) {failed.push(folder.name+" "+e.toString());}
        finally {
            if (p && app.project===p && p.file &&
                (p.file.fsName===source.fsName || p.file.fsName===output.fsName)) {
                p.close(CloseOptions.DO_NOT_SAVE_CHANGES);
            }
        }
    }
    alert("Structure checks passed: "+done+"\nInspect samples and fonts separately.\n"+failed.join("\n"));
})();
