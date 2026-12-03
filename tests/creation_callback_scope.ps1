#requires -Version 5.1
# Phase-only diagnostic. Original Check callback, no creator/preflight child.
param([ValidateSet('Generate','Driver')][string]$ScopeAction,
    [string]$ScopePackage,[string]$ScopeRoot,[string]$ScopeHarness='',[switch]$ScopeInvokeMock)
$ErrorActionPreference='Stop'
if($ScopeAction -ceq 'Generate'){
    if($ScopeRoot -notmatch '^G:\\' -or (Test-Path -LiteralPath $ScopeRoot)){throw 'fresh_g_scope_root_required'}
    [void](New-Item -ItemType Directory -Path $ScopeRoot)
    $original=[IO.File]::ReadAllText((Join-Path $ScopePackage 'CreateNexus.ps1'))
    $inputLine='$state.InputData=Get-CreationInput $fields.Label.Text $fields.Root.Text $fields.Port.Text'
    $factoryLine="$"+"state.Job=Start-CreationChild $"+"state.InputData 'PREFLIGHT'"
    $catchLine='}catch{$buttons.Check.Enabled=$false;'
    foreach($marker in @($inputLine,$factoryLine,$catchLine)){
        if(($original.Split(@($marker),[StringSplitOptions]::None)).Count -ne 2){throw 'scope_seam_not_unique'}
    }
    $observe=@'
$global:CreationScope.Phase='input'
$global:CreationScope.ParameterPresence=@(($fields.Label.Text.Length -gt 0),($fields.Root.Text.Length -gt 0),($fields.Port.Text.Length -gt 0))
'@
    # Inspect command discovery ONLY after the original input call returns or
    # throws; never prime its lookup before observing the original invocation.
    $presence=@'
foreach($fixedName in @('Get-CreationInput','Start-CreationChild','Get-CreationColor')){
 $command=$ExecutionContext.SessionState.InvokeCommand.GetCommand($fixedName,[Management.Automation.CommandTypes]::Function)
 $global:CreationScope.CommandPresence[$fixedName]=($null -ne $command)
 if($fixedName -ceq 'Start-CreationChild' -and $command){
  $global:CreationScope.FactoryIsTestMock=$command.ScriptBlock.ToString().Contains('global:CreationGuiProbe.FactoryCalls.Add')
 }
}
'@
    $observeCatch=@'
}catch{
$global:CreationScope.ExceptionType=$_.Exception.GetType().FullName
$id=$_.FullyQualifiedErrorId
$global:CreationScope.ErrorId=if($id -cmatch '\A[A-Za-z0-9_.-]{1,160}\z'){$id}else{'identifier_not_allowlisted'}
$global:CreationScope.Caught=$true
if($global:CreationScopeOutput){
 @{phase=$global:CreationScope.Phase;exception_type=$global:CreationScope.ExceptionType
   fully_qualified_error_id=$global:CreationScope.ErrorId;parameter_presence=$global:CreationScope.ParameterPresence
   command_presence=$global:CreationScope.CommandPresence;factory_is_test_mock=$global:CreationScope.FactoryIsTestMock
 }|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $global:CreationScopeOutput
}
$buttons.Check.Enabled=$false;
'@
    $observeCatch=$observeCatch.Replace('$global:CreationScope.Caught=$true',
        ('$global:CreationScope.Caught=$true'+"`n"+$presence))
    $barrierCode='$global:CreationScope.Phase=''factory_barrier'';'+"`n"+$presence+"`n"+'throw ''scope_fixture_barrier'''
    $instrumented=$original.Replace($inputLine,($observe+"`n"+$inputLine)).
        Replace($factoryLine,$barrierCode).
        Replace($catchLine,$observeCatch)
    # Source root points ONLY to the already-verified original frozen package.
    # The generated file is explicitly test-only, not a distribution artifact.
    $instrumented=$instrumented.Replace('$PSScriptRoot',("'"+$ScopePackage.Replace("'","''")+"'"))
    foreach($context in @('File','DotFunction')){
        $out=Join-Path $ScopeRoot $context;[void](New-Item -ItemType Directory -Path $out)
        $driver=". '"+$PSCommandPath.Replace("'","''")+"' -ScopeAction Driver -ScopeRoot '"+$out.Replace("'","''")+"'"
        if($context -ceq 'File'){
            $entry=$instrumented.Replace("if(`$MyInvocation.InvocationName -ne '.')",($driver+"`nif(`$MyInvocation.InvocationName -ne '.')"))
        }else{
            $tokens=$null;$errors=$null
            $ast=[Management.Automation.Language.Parser]::ParseInput($instrumented,[ref]$tokens,[ref]$errors)
            if($errors.Count){throw 'scope_ast_failed'}
            $function=$ast.Find({param($node) $node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq 'Show-CreationCandidate'},$false).Extent.Text
            $entry=". '"+(Join-Path $ScopePackage 'CreateNexus.ps1').Replace("'","''")+"'`n"+$function+"`n"+$driver+"`ntry{Show-CreationCandidate}catch{exit 2}"
        }
        [IO.File]::WriteAllText((Join-Path $out 'entry.ps1'),$entry,[Text.UTF8Encoding]::new($false))
    }
    if($ScopeHarness){
        # Exact prior blocked harness, with diagnostic callback source only.
        # Same original fault/oracles, but the unconditional factory barrier
        # ensures this is a phase diagnostic, NOT a modal-fault execution.
        $out=Join-Path $ScopeRoot 'BroaderHarness';[void](New-Item -ItemType Directory -Path $out)
        $observed=Join-Path $out 'observed-source.ps1'
        $broaderSource=$instrumented
        if($ScopeInvokeMock){
            # Only the already-recognized original test factory may execute.
            # Then immediately request PRE-CONSENT Close; never reach Create.
            $invoke=@'
if(-not $global:CreationScope.FactoryIsTestMock){throw 'scope_mock_required'}
ORIGINAL_FACTORY_LINE
$global:CreationScope.Phase='mock_factory_returned'
@{phase=$global:CreationScope.Phase;factory_is_test_mock=$true
 command_presence=$global:CreationScope.CommandPresence;parameter_presence=$global:CreationScope.ParameterPresence
}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $global:CreationScopeOutput
$form.Close()
'@
            $broaderSource=$broaderSource.Replace($barrierCode,
                ($presence+"`n"+$invoke.Replace('ORIGINAL_FACTORY_LINE',$factoryLine)))
        }
        [IO.File]::WriteAllText($observed,$broaderSource,[Text.UTF8Encoding]::new($false))
        $prior=[IO.File]::ReadAllText($ScopeHarness)
        $marker='$original=[IO.File]::ReadAllText((Join-Path $Bundle ''CreateNexus.ps1''))'
        if(($prior.Split(@($marker),[StringSplitOptions]::None)).Count -ne 2){throw 'prior_scope_marker_not_unique'}
        $setup=@'
$global:CreationScope=[pscustomobject]@{Phase='before_form';CommandPresence=@{};ParameterPresence=@()
 ExceptionType=$null;ErrorId=$null;Caught=$false;Ticks=0;FormSeen=$false;NativeCalls=0;FactoryIsTestMock=$false}
$global:CreationScopeOutput=Join-Path $Root 'scope-result.json'
'@
        $prior=$prior.Replace($marker,($setup+"`n"+'$original=[IO.File]::ReadAllText('+"'"+$observed.Replace("'","''")+"'"+')'))
        [IO.File]::WriteAllText((Join-Path $out 'entry.ps1'),$prior,[Text.UTF8Encoding]::new($false))
    }
    $hashes=@{}
    Get-ChildItem -LiteralPath $ScopeRoot -Filter 'entry.ps1' -Recurse|ForEach-Object {
        $hashes[$_.FullName.Substring($ScopeRoot.Length+1)]=(Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()
    }
    $hashes|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $ScopeRoot 'entries-before.json')
    return
}
if($ScopeAction -cne 'Driver'){throw 'scope_action_required'}
Add-Type -AssemblyName System.Windows.Forms
$global:CreationScope=[pscustomobject]@{Phase='before_form';CommandPresence=@{};ParameterPresence=@()
    ExceptionType=$null;ErrorId=$null;Caught=$false;Ticks=0;FormSeen=$false;NativeCalls=0;FactoryIsTestMock=$false}
$global:CreationScopeOutput=Join-Path $ScopeRoot 'result.json'
$scopeDriver=New-Object Windows.Forms.Timer;$scopeDriver.Interval=50
$scopeDriver.Add_Tick({
    $global:CreationScope.Ticks++
    $form=@([Windows.Forms.Application]::OpenForms|Where-Object {$_.Text -ceq 'Nexus - create local candidate'})|Select-Object -First 1
    if(-not $form){return}
    $global:CreationScope.FormSeen=$true
    $c=@{};foreach($control in $form.Controls[0].Controls){if($control.Name){$c[$control.Name]=$control}}
    if($global:CreationScope.Phase -ceq 'before_form'){
        $c.Root.Text=Join-Path $ScopeRoot 'fresh child';$c.Port.Text='25436'
        $c.Check.PerformClick()
        # The only altered native-call expression is an unconditional barrier.
        # No mock, shell, socket, creator or state API is called.
        if(-not $global:CreationScope.Caught){
            $global:CreationScope.Phase='observer_did_not_capture'
        }
        @{phase=$global:CreationScope.Phase;command_presence=$global:CreationScope.CommandPresence
            parameter_presence=$global:CreationScope.ParameterPresence
            exception_type=$global:CreationScope.ExceptionType;fully_qualified_error_id=$global:CreationScope.ErrorId
            factory_is_test_mock=$global:CreationScope.FactoryIsTestMock
            original_form_visible=$form.Visible;real_desktop_gate_bypassed=$false
            actual_native_Docker_socket_token_browser_clipboard_calls=0
        }|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $ScopeRoot 'result.json')
        $scopeDriver.Stop();$form.Close()
    }
}.GetNewClosure())
$scopeDriver.Start()
