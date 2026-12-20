Class PackLedger.Rest Extends %CSP.REST
{
XData UrlMap
{
<Routes>
<Route Url="/lot/:item" Method="GET" Call="Lot"/>
</Routes>
}

ClassMethod Lot(item As %String) As %Status
{
    set %response.ContentType="application/json"
    write ..Pick(item).%ToJSON()
    quit 1
}

ClassMethod Pick(item As %String) As %DynamicObject
{
    set out={"ship":"2026-12-14","exclusiveCutoff":"2027-01-04","status":"no eligible lot"}
    set out.item=item
    set sql="SELECT TOP 1 uid, quantity, expirationDate FROM SC_Data.ProductInventory WHERE productId=? AND siteLocationId='LOC-WARE-001' AND quantity>0 AND expirationDate >= '2027-01-05 00:00:00' ORDER BY expirationDate,uid"
    set r=##class(%SQL.Statement).%ExecDirect(,sql,item)
    if r.%SQLCODE<0 { set out.status="query error" quit out }
    if r.%Next() {
        set out.status="eligible",out.row=r.uid,out.units=+r.quantity,out.expiry=r.expirationDate
    }
    quit out
}

ClassMethod ImportSnapshot(path As %String) As %Status
{
    set stream=##class(%Stream.FileCharacter).%New()
    set sc=stream.LinkToFile(path)
    if '$system.Status.IsOK(sc) { quit sc }
    set header=stream.ReadLine()
    if header'="id,LocationId,ProductId,Quantity,UoM,ExpirationDate" { quit $$$ERROR($$$GeneralError,"Unexpected CSV header") }
    set r=##class(%SQL.Statement).%ExecDirect(,"SELECT COUNT(*) AS N FROM SC_Data.ProductInventory")
    if 'r.%Next() { quit $$$ERROR($$$GeneralError,"Inventory unavailable") }
    if r.N { quit $$$ERROR($$$GeneralError,"Requires empty demo inventory") }
    tstart
    while 'stream.AtEnd {
        set line=stream.ReadLine()
        continue:line=""
        if $length(line,",")'=6 { set sc=$$$ERROR($$$GeneralError,"Unexpected CSV row") quit }
        set a=##class(SC.Data.ProductInventory).%New()
        set a.uid=$piece(line,",",1),a.siteLocationId=$piece(line,",",2),a.productId=$piece(line,",",3)
        set a.quantity=$piece(line,",",4),a.quantityUom=$piece(line,",",5),a.expirationDate=$piece(line,",",6)
        set sc=a.%Save()
        quit:'$system.Status.IsOK(sc)
    }
    if $system.Status.IsOK(sc) { tcommit } else { trollback 1 }
    quit sc
}
}
